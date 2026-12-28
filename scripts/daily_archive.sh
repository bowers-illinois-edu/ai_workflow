#!/bin/bash
# Daily maintenance for the Claude Code transcripts, run by launchd.
#
# Three steps, in this order. The archive comes first because it is the one
# that protects against loss: Claude Code prunes old sessions, and once a
# deletion reaches Backblaze and retention expires, nothing else holds them.
# The corpus is rebuilt second, from the archive and not from
# ~/.claude/projects, because only the archive still holds the sessions Claude
# Code has deleted. Until 2026-11-19 it was built from ~/.claude/projects and
# had silently lost August and September.
#
# The third step counts Jake's turns per month in the corpus, the archive, and
# ~/.claude/projects, and reports any month where the corpus is short. Jake
# chose on 2026-11-19 to hear about a short month in two places: a Mac
# notification that opens a note saying what to do, and a warning from the
# `today` skill, which reads corpus_check.txt beside the corpus. On 2026-12-07
# he asked for Slack in place of the notification: when the file named in
# SLACK_FILE below exists, the job posts there and uses the notification only
# if the post fails.
#
# Every step is additive and safe to run while Claude Code is writing. A run
# that catches a partial last line is picked up by the next one.
#
# Install:  make install-archive-agent
# Log:      ~/Library/Logs/claude-archive.log

set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG="$HOME/Library/Logs/claude-archive.log"
mkdir -p "$(dirname "$LOG")"

# The same defaults the two Python scripts use, so all three agree on where
# the archive and the corpus are.
ARCHIVE="${CLAUDE_TRANSCRIPT_ARCHIVE:-$HOME/Claude_Transcript_Archive}"
CORPUS="${FIRST_READER_CORPUS:-$HOME/Claude_Transcript_Archive/corpus.jsonl}"
CHECK="$(dirname "$CORPUS")/corpus_check.txt"
MINE="$REPO/skills/first-reader/scripts/mine_transcripts.py"

# Jake, 2026-12-07: he dislikes desktop notifications and wants the job's
# messages in Slack, which he opens when he chooses. This file holds the
# address of a Slack incoming webhook. It is a secret, kept outside every
# repository. On a machine without the file nothing below posts to Slack.
SLACK_FILE="${CLAUDE_ARCHIVE_SLACK_FILE:-$HOME/.config/claude_archive/slack_webhook}"
VAULT="$HOME/Documents/Obsidian Vault"

# post_to_slack MESSAGE: succeeds only when Slack accepted the message.
post_to_slack() {
  [ -f "$SLACK_FILE" ] || return 1
  /usr/bin/env python3 "$REPO/scripts/slack_post.py" --webhook-file "$SLACK_FILE" "$1" \
    >>"$LOG" 2>&1
}

# desktop_notify MESSAGE FILE: a Mac notification that opens FILE on a click.
# Used when there is no Slack file, and when Slack could not be reached.
desktop_notify() {
  local message="$1" file="$2" notifier url
  if [ -n "${CLAUDE_ARCHIVE_NOTIFY:-}" ]; then
    "$CLAUDE_ARCHIVE_NOTIFY" "$message" "$file"
    return
  fi
  # launchd's PATH has no Homebrew folder, so look there by name too.
  notifier="$(command -v terminal-notifier || echo /opt/homebrew/bin/terminal-notifier)"
  case "$file" in
    "$VAULT"/*)
      url="obsidian://open?path=$(/usr/bin/python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$file")" ;;
    *) url="file://$file" ;;
  esac
  if [ -x "$notifier" ]; then
    "$notifier" -title "Claude transcript archive" -message "$message" -open "$url" >>"$LOG" 2>&1
  else
    /usr/bin/osascript -e "display notification \"$message\" with title \"Claude transcript archive\"" \
      >>"$LOG" 2>&1
  fi
}

# Jake is often typing while this job runs. A turn typed after the copy below
# is not in the archive or the corpus until the next night, so the check must
# not call it missing. Taken before the copy, in UTC as the transcripts are.
STARTED="$(date -u +%Y-%m-%dT%H:%M:%S)"

{
  /usr/bin/env python3 "$REPO/scripts/archive_transcripts.py"
  /usr/bin/env python3 "$MINE" --root "$ARCHIVE/projects" --tail 0 --out "$CORPUS"
} >>"$LOG" 2>&1

mkdir -p "$(dirname "$CHECK")"
/usr/bin/env python3 "$MINE" --check "$CORPUS" --root "$ARCHIVE/projects" \
  --live "$HOME/.claude/projects" --typed-before "$STARTED" >"$CHECK.partial" 2>>"$LOG"
status=$?
mv "$CHECK.partial" "$CHECK"

# Jake, 2026-11-19: a click on the notification should land him where his
# next action is clear. So a short month gets a note naming it and the one
# thing to do, in his Obsidian vault when there is one and beside the corpus
# otherwise, and the notification opens that note.
if [ -d "$VAULT" ]; then
  NOTE="$VAULT/transcript_corpus_check.md"
else
  NOTE="$(dirname "$CORPUS")/transcript_corpus_check.md"
fi

if [ "$status" -ne 0 ]; then
  months="$(cut -d' ' -f1 "$CHECK" | sort -u | tr '\n' ' ')"
  months="${months% }"
  message="The transcript corpus is missing turns for $months. Click for what to do."
  { echo "corpus check: missing turns for $months"; cat "$CHECK"; } >>"$LOG"
  cat >"$NOTE" <<NOTE_END
# Transcript corpus is missing turns

Written by scripts/daily_archive.sh on $(date '+%Y-%m-%d at %H:%M').

The nightly check found fewer of your turns in
$CORPUS than in the transcripts for: $months.

Each line of $CHECK reads: month, where the turns were counted (archive or
live, meaning Claude Code's own folder), turns there, turns in the corpus.

$(cat "$CHECK")

What to do: open a Ghostty tab and run

    cd ~/repos/ai_workflow && claude

then ask Claude Code to read $CHECK and
~/Library/Logs/claude-archive.log and fix what they report. This note is
deleted the first night nothing is short.
NOTE_END
  # In Slack there is nothing to click, so the message says what to do.
  slack_text="The transcript corpus is missing turns for $months.
What to do: open a Ghostty tab and run
    cd ~/repos/ai_workflow && claude
then ask Claude Code to read $CHECK and ~/Library/Logs/claude-archive.log and fix what they report."
  post_to_slack "$slack_text" || desktop_notify "$message" "$NOTE"
else
  rm -f "$NOTE"
fi

# Jake, 2026-12-07: tell him when a new Claude model has written the 435
# replies the monthly report needs to compare it with the model it replaced.
# Not by a desktop notification, which he does not want: the notice goes in
# new_model_notice.txt beside the corpus, where the today skill shows it
# until running the report deletes it, and to Slack when the Slack file
# exists. models_announced.txt keeps each model from being announced twice.
# A failure here must not change the job's status.
NOTICE="$(dirname "$CORPUS")/new_model_notice.txt"
notice="$(/usr/bin/env python3 "$REPO/scripts/new_model_notice.py" --corpus "$CORPUS" \
  --announced "$(dirname "$CORPUS")/models_announced.txt" 2>>"$LOG")" \
  || echo "new_model_notice.py failed" >>"$LOG"
if [ -n "$notice" ]; then
  printf '%s\n' "$notice" >>"$NOTICE"
  echo "new model notice: $notice" >>"$LOG"
  # With no Slack file the today skill is the only place the notice shows,
  # as Jake chose before he set Slack up. With one, a post that fails falls
  # back to the desktop, and a click there opens the notice.
  if [ -f "$SLACK_FILE" ]; then
    post_to_slack "$notice" || desktop_notify "$(printf '%s\n' "$notice" | head -n 1)" "$NOTICE"
  fi
fi

# Jake's private repository may hold a job that needs the fresh corpus. A
# failure there must not change the status of the archive.
EXTRA="${CLAUDE_ARCHIVE_EXTRA:-$HOME/repos/ai_workflow_private/writing_page/nightly.sh}"
if [ -x "$EXTRA" ]; then
  "$EXTRA" >>"$LOG" 2>&1 || echo "extra nightly job failed: $EXTRA" >>"$LOG"
fi

# Keep the log from growing without limit; a year of daily lines is plenty.
if [ -f "$LOG" ] && [ "$(wc -l <"$LOG")" -gt 800 ]; then
  tail -n 400 "$LOG" >"$LOG.trim" && mv "$LOG.trim" "$LOG"
fi

exit "$status"
