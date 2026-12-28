#!/usr/bin/env python3
"""Build a (prose, reaction) corpus from Claude Code transcripts.

Claude Code appends every session to a JSONL file under
~/.claude/projects/<flattened-cwd>/<session-id>.jsonl. Most records in those
files are machinery: tool calls, tool results, slash-command echoes,
notifications from other agents, injected reminders. This script pulls out
the two kinds of record that carry evidence about how a person reads, and
pairs them:

  * every turn the person actually typed, and
  * the assistant prose that immediately preceded it.

The pair is the unit of evidence. A complaint on its own ("what family?")
records the objection but not the sentence that caused it, and a persona
built from objections alone learns a vocabulary of complaint rather than a
set of failures to look for.

A person also says things in the middle of a turn, and Claude Code writes
those in two other shapes: a message typed while Claude is still working,
and an answer picked or typed in a dialog that Claude opened. Neither is a
row. Each is kept on the row of the turn it was said in, in two lists (see
"Output" below), so that the rows and their fields stay what they were
before 2026-12-07, when the script began to read them.

Usage:
    python3 mine_transcripts.py                       # writes the Dropbox corpus
    python3 mine_transcripts.py --out corpus.jsonl    # or anywhere you name
    python3 mine_transcripts.py --root ~/.claude/projects --since 2026-06-01 \
        --project fully-specified --tail 4000 --out corpus.jsonl

With no --out the corpus goes to ~/Claude_Transcript_Archive/corpus.jsonl, or
to $FIRST_READER_CORPUS if that is set. It is kept out of both repositories on
purpose, and out of ~/Library/CloudStorage, where macOS would deny a scheduled
job access. See default_corpus_path below.

--root may also name the archive's projects folder,
~/Claude_Transcript_Archive/projects, which holds the same sessions gzipped
and keeps the ones Claude Code has deleted. The nightly job builds from there.

    python3 mine_transcripts.py --check corpus.jsonl \
        --root ~/Claude_Transcript_Archive/projects --live ~/.claude/projects \
        --typed-before 2026-12-14T15:30:00

builds nothing. It prints one line, "month source turns-in-source
turns-in-corpus", for each month in which the corpus holds fewer turns than
the archive or Claude Code's folder, and exits 1 when there is any. With
--typed-before (UTC) it counts only turns typed before that time. The nightly
job passes the time it started, for the reason given in check_corpus.

Output is one JSON object per line, sorted by timestamp, one for each turn
the person typed at a prompt, words typed after a slash command or "!"
included:
    {"n", "ts", "project", "session", "model", "assistant", "human",
     "typed_while_working", "dialog_answers"}
where "model" names the model that wrote the assistant prose. The last two
are lists, empty when the person said nothing more before the next turn he
typed at a prompt in that session:
    "typed_while_working": [{"ts", "model", "assistant", "human"}, ...]
        each message typed while Claude was working, paired with the prose
        Claude had written just before it, as a row is;
    "dialog_answers": [{"ts", "model", "assistant", "question", "answer",
                        "typed", "notes"}, ...]
        each question of a dialog with the answer given. "typed" is true
        when the person typed the answer and false when he picked options
        that Claude wrote; "notes" is what he added to an option, or "".

Exit status: 0 when the corpus is non-empty, 1 when it is empty (which
almost always means --root points somewhere with no transcripts, and a
silent empty file would read as "this person never complained").

Stdlib only, offline, no third-party dependencies.
"""

import argparse
import collections
import datetime
import glob
import gzip
import json
import os
import re
import sys
import zlib

DEFAULT_ROOT = os.path.expanduser("~/.claude/projects")
DEFAULT_TAIL = 2500

# Where the corpus lives when --out is not given. It belongs in neither
# repository: it spans every project the person has used Claude Code on, so it
# holds other people's unpublished work, students' job materials, confidential
# peer reviews, and personal notes.
#
# It also must not sit under ~/Library/CloudStorage. macOS denies a launchd job
# access there, so a scheduled refresh would fail every night while still
# working when run by hand. A plain home directory works for background jobs
# and is picked up by whole-disk backup.
CORPUS_DIRNAME = "Claude_Transcript_Archive"

# Text the person "sent" that they did not write as prose. Each is injected by
# the harness or by another agent, so none of it is evidence about reading.
MACHINERY_PREFIXES = (
    "<local-command",
    "<command-name",
    "<command-message",
    "<command-args",
    "<user-memory",
    "<system-reminder",
    "<bash-",
    "[Request interrupted",
    "Caveat:",
    "Another Claude session",
)


def text_of(msg):
    """Prose in one message record, ignoring tool calls and tool results.

    The harness stores content either as a bare string or as a list of typed
    blocks. Only "text" blocks are prose; a tool_result is data the person
    never read as writing, and counting it as prose would put transcript
    noise into the corpus.
    """
    content = (msg or {}).get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content
                         if isinstance(b, dict) and b.get("type") == "text")
    return ""


def is_machinery(text):
    """True when the text was injected rather than typed."""
    return text.lstrip().startswith(MACHINERY_PREFIXES)


def is_human_turn(rec):
    """True when a person typed this record.

    Recent records carry origin.kind == "human", which is decisive: it
    separates a typed turn from a task notification or a message forwarded
    from another agent. Older records predate that field, so promptSource
    stands in for them.
    """
    if rec.get("type") != "user" or rec.get("isMeta"):
        return False
    origin = (rec.get("origin") or {}).get("kind")
    if origin is not None:
        return origin == "human"
    return bool(rec.get("promptSource"))


# Messages that Claude Code marks as sent by a program and that Jake may have
# typed, as (session, time). Nothing in such a record settles who typed it. He
# asked on 2026-12-28 for all of the text he types, so a doubtful one is kept.
KEPT_BY_NAME = {
    ("ab5c8c4f-4c22-4192-9e64-e4223026540b", "2026-09-08T02:31:51.514Z"),  # "help"
}


def sent_by_a_program(rec):
    """True for a prompt that a program sent through `claude -p`. Both marks
    are needed: an editor or the desktop app can also leave out the origin,
    and the person types there."""
    return (rec.get("entrypoint") == "sdk-cli"
            and (rec.get("origin") or {}).get("kind") is None)


COMMAND_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.DOTALL)
BASH_INPUT = re.compile(r"<bash-input>(.*?)</bash-input>", re.DOTALL)


def words_after_a_command(rec):
    """What the person typed after a slash command, or after "!" to run a
    shell command, or "" when the record is neither. Claude Code wraps both
    in tags. Only a terminal session counts, because an editor sends commands
    such as /model when the person picks from a menu."""
    if (rec.get("type") != "user" or rec.get("isMeta")
            or rec.get("entrypoint") != "cli"):
        return ""
    text = text_of(rec.get("message")).lstrip()
    if text.startswith("<bash-input>"):
        found = BASH_INPUT.search(text)
    elif text.startswith("<command-"):
        found = COMMAND_ARGS.search(text)
    else:
        return ""
    return found.group(1).strip() if found else ""


def typed_while_working(rec):
    """The words of a message the person typed while Claude was working, or
    "" when the record is not one.

    Claude Code writes such a message as an attachment of type
    "queued_command" and uses the same type for text nobody typed. The mode
    separates a prompt from a notice that a background task ended. The
    origin separates the person from another agent, whose messages are also
    marked isMeta. Three records of October 2026 are prompts with no origin
    at all, and the person typed all three, so a missing origin does not
    disqualify a record.
    """
    if rec.get("type") != "attachment":
        return ""
    att = rec.get("attachment") or {}
    if att.get("type") != "queued_command" or att.get("commandMode") != "prompt":
        return ""
    if att.get("isMeta") or rec.get("isMeta"):
        return ""
    origin = (att.get("origin") or {}).get("kind")
    if origin is not None and origin != "human":
        return ""
    # A message sent with a pasted image is a list of blocks, as in a typed
    # turn, so the same reader applies.
    text = text_of({"content": att.get("prompt")}).strip()
    return "" if is_machinery(text) else text


DIALOG_TOOL = "AskUserQuestion"


def dialogs_opened(rec):
    """The dialogs an assistant record opens, as {id: questions}. The answer
    comes back as a tool result, the shape every tool's output has, and the
    id is what tells a dialog's result from the others."""
    content = (rec.get("message") or {}).get("content")
    if not isinstance(content, list):
        return {}
    return {b.get("id"): (b.get("input") or {}).get("questions") or []
            for b in content
            if isinstance(b, dict) and b.get("type") == "tool_use"
            and b.get("name") == DIALOG_TOOL}


def only_offered_options(answer, labels):
    """True when the answer to a question that allows several options holds
    nothing but options Claude offered. Claude Code joins the picked ones
    with ", ", and a label can hold ", " itself, so the answer cannot be
    split there. The labels are taken out instead, longest first, and what
    is left must be only the commas between them."""
    rest = answer
    for label in sorted((l for l in labels if isinstance(l, str) and l),
                        key=len, reverse=True):
        rest = rest.replace(label, "")
    return not rest.replace(",", "").strip()


def was_typed(answer, question):
    """True when the person typed the answer. Claude wrote the words of every
    option, so an answer picked from the options is not his prose."""
    labels = [o.get("label") for o in question.get("options") or []
              if isinstance(o, dict)]
    return not (answer in labels or (
        question.get("multiSelect") and only_offered_options(answer, labels)))


def answers_before_closing(rec, opened):
    """What the person answered in a dialog he closed before the last
    question, in the form dialog_answers returns. Claude Code marks the result
    as an error and keeps the answers only in its text, where each question
    is followed by "Answer: ..." or "(No answer provided)"."""
    content = (rec.get("message") or {}).get("content")
    if rec.get("type") != "user" or not isinstance(content, list):
        return []
    out = []
    for block in content:
        if not (isinstance(block, dict) and block.get("is_error")
                and block.get("type") == "tool_result"
                and block.get("tool_use_id") in opened):
            continue
        text = text_of({"content": block.get("content")})
        questions = [q for q in opened[block["tool_use_id"]]
                     if isinstance(q, dict) and q.get("question")]
        # An answer ends where the next question or the closing note begins.
        ends = ['\n- "%s"' % q["question"] for q in questions] + ["\n\nNote: "]
        for q in questions:
            _, found, rest = text.partition(
                '- "%s"\n  Answer: ' % q["question"])
            if not found:
                continue
            answer = rest[:min([rest.find(e) for e in ends if e in rest]
                               or [len(rest)])].strip()
            if answer:
                out.append({"question": q["question"], "answer": answer,
                            "typed": was_typed(answer, q), "notes": ""})
    return out


def dialog_answers(rec, opened):
    """What the person answered in a dialog: one {"question", "answer",
    "typed", "notes"} per question, in the order Claude asked them. Empty
    for any other record, and for a dialog he closed, which Claude Code marks
    is_error and answers_before_closing reads.
    """
    content = (rec.get("message") or {}).get("content")
    result = rec.get("toolUseResult")
    if (rec.get("type") != "user" or not isinstance(content, list)
            or not isinstance(result, dict)):
        return []
    if not any(isinstance(b, dict) and b.get("type") == "tool_result"
               and b.get("tool_use_id") in opened and not b.get("is_error")
               for b in content):
        return []
    answers = result.get("answers")
    if not isinstance(answers, dict):
        return []
    notes = result.get("annotations")
    out = []
    for q in result.get("questions") or []:
        if not isinstance(q, dict):
            continue
        asked = q.get("question")
        answer = answers.get(asked)
        if not isinstance(answer, str) or not answer.strip():
            continue
        # Older dialogs have no annotations, and most answers have no note.
        note = notes.get(asked) if isinstance(notes, dict) else None
        note = note.get("notes") if isinstance(note, dict) else None
        out.append({"question": asked, "answer": answer,
                    "typed": was_typed(answer, q), "notes": note or ""})
    return out


# An archived copy is <session>.jsonl.gz. When Claude Code rewrites a session
# without growing it, archive_transcripts.py first keeps the old copy as
# <session>.<YYYY-MM-DD>.jsonl.gz, because the rewrite may have dropped text.
SNAPSHOT_DATE = re.compile(r"\.\d{4}-\d{2}-\d{2}$")


def session_files(root):
    """Session files directly under each project folder of root, plain or
    gzipped. Subagent transcripts sit one level deeper, under
    <project>/<session>/subagents/, and are left out: a turn there is a prompt
    one agent wrote to another, not something the person typed."""
    paths = glob.glob(os.path.join(root, "*", "*.jsonl"))
    paths += glob.glob(os.path.join(root, "*", "*.jsonl.gz"))
    return sorted(paths)


def session_id(path):
    """The bare session id, the same for the live file, its archived copy,
    and any dated snapshot, so rows from all three join to one session."""
    name = os.path.basename(path)
    for ending in (".jsonl.gz", ".jsonl"):
        if name.endswith(ending):
            name = name[:-len(ending)]
            break
    return SNAPSHOT_DATE.sub("", name)


def records_in(path):
    """Yield the JSON records of one session file, plain or gzipped.

    Transcripts are appended to live, so a half-written last line is normal
    and is skipped. A damaged gzip file yields what could be read before the
    damage, so one bad file never keeps the other sessions out of the corpus.
    """
    opener = gzip.open if path.endswith(".gz") else open
    try:
        with opener(path, "rt", errors="replace") as handle:
            for line in handle:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue
    except (OSError, EOFError, zlib.error):
        return


def mine(root, since=None, project=None, tail=DEFAULT_TAIL, left_out=None):
    """Return the (assistant prose, human turn) pairs found under root.

    root is either Claude Code's own folder (~/.claude/projects) or the
    archive's projects folder, which holds the same sessions gzipped and keeps
    the ones Claude Code has deleted. Pairing is per session file. Walking one
    file in order and remembering the last assistant prose is enough, and it
    keeps sessions from contaminating each other, which matters when two
    sessions ran at once on the same project.

    A turn found in two copies of one session (a dated snapshot and the
    current copy) is one turn and is kept once.

    What the person said during a turn (a message typed while Claude was
    working, an answer in a dialog) goes on the row of the turn it was said
    in, the last row before it in that session, in that row's
    "typed_while_working" or "dialog_answers" list. When the session has no
    row yet, as when it opens with a slash command, words he typed become a
    row themselves. An option he picked there is Claude's text and gets no
    row. It is appended to left_out when the caller passes a list, so that
    the caller can report it.

    Words typed after a slash command or after "!" are a row too. A prompt
    that a program sent is not. Jake, 2026-12-28: "I want you to use all of
    the text that I myself type."
    """
    pairs = []
    seen = {}             # key of a typed turn -> its row
    seen_during = set()   # what was said during turns, across both copies

    def cut(prose):
        return prose[-tail:] if tail else prose

    # The two functions below are called from the loop and pair the words with
    # the session, prose, and model that the loop holds at that moment.
    def row_for(ts, typed, prose):
        """The row for words the person typed, made the first time they are
        seen. The other copy of the session gives the same words again."""
        if since and ts[:10] < since:
            return None
        key = (session, ts, typed)
        if key not in seen:
            seen[key] = {"ts": ts, "project": proj, "session": session,
                         "model": previous_model, "assistant": cut(prose),
                         "human": typed,
                         "typed_while_working": [], "dialog_answers": []}
            pairs.append(seen[key])
        return seen[key]

    def keep_during(row, field, item):
        """Put one thing said during a turn on its row, once, and return the
        row the person is now in."""
        if since and item["ts"][:10] < since:
            return row
        if row is None:
            # A typed answer responds to the question, so the question joins
            # the prose. A note typed beside a picked option is his text too.
            asked = item.get("question")
            typed = item.get("human") or (
                item["answer"] if item["typed"] else item["notes"])
            if typed:
                prose = "\n\n".join(p for p in (previous_prose, asked) if p)
                return row_for(item["ts"], typed, prose)
        key = (session, field, item["ts"],
               item.get("human") or item.get("question"))
        if key in seen_during:
            return row
        seen_during.add(key)
        item = dict(item, model=previous_model, assistant=cut(previous_prose))
        if row is not None:
            row[field].append(item)
        elif left_out is not None:
            left_out.append(dict(item, project=proj, session=session,
                                 field=field))
        return row

    for path in session_files(root):
        proj = os.path.basename(os.path.dirname(path))
        if project and project not in proj:
            continue
        session = session_id(path)
        previous_prose = ""
        previous_model = ""
        row = None       # the typed turn the person is in, once there is one
        opened = {}      # dialogs Claude has opened in this file
        for rec in records_in(path):
            if rec.get("type") == "assistant":
                opened.update(dialogs_opened(rec))
                prose = text_of(rec.get("message")).strip()
                # A reply that is only a tool call carries no prose. Keeping
                # the previous prose, and the model that wrote it, is what
                # makes the pair meaningful for the many complaints that
                # follow a tool call.
                if prose:
                    previous_prose = prose
                    previous_model = (rec.get("message") or {}).get("model") or ""
                continue
            ts = rec.get("timestamp", "")
            said = typed_while_working(rec)
            if said:
                row = keep_during(row, "typed_while_working",
                                  {"ts": ts, "human": said})
            for answer in (dialog_answers(rec, opened)
                           or answers_before_closing(rec, opened)):
                row = keep_during(row, "dialog_answers", dict(answer, ts=ts))
            typed = words_after_a_command(rec)
            if not typed and is_human_turn(rec):
                typed = text_of(rec.get("message")).strip()
                if is_machinery(typed) or (
                        sent_by_a_program(rec)
                        and (session, ts) not in KEPT_BY_NAME):
                    continue
            if typed:
                row = row_for(ts, typed, previous_prose)

    pairs.sort(key=lambda r: r["ts"])
    for i, row in enumerate(pairs):
        row["n"] = i
        # Two copies of a session are read one after the other, so what was
        # said during a turn can arrive out of order. The sort is stable,
        # which keeps the questions of one dialog in the order asked.
        row["typed_while_working"].sort(key=lambda m: m["ts"])
        row["dialog_answers"].sort(key=lambda m: m["ts"])
    return pairs


def turns_by_month(rows):
    return collections.Counter(r["ts"][:7] for r in rows)


def check_corpus(corpus_path, archive_root, live_root, typed_before=None):
    """Months where the corpus holds fewer turns than a source of them.

    Returns (month, source, turns in source, turns in corpus) for each short
    month, sorted. Two sources, because each catches a different failure:
    fewer than the archive means the corpus was built from the wrong place;
    fewer than Claude Code's folder means the archive step failed and new
    sessions are not being kept.

    The nightly job often runs while a session is open. A turn typed after the
    job copied the sessions cannot be in the corpus until the next night, so
    it is not missing. The job therefore passes the time it started as
    typed_before, "YYYY-MM-DDTHH:MM:SS" in UTC, and only turns typed before
    that second are counted. The same limit applies to the corpus. The copy
    can catch a turn typed just after the start, and counting that turn in
    the corpus alone would make up for one that was lost.

    Without typed_before, turns typed after the corpus was written are left
    out. That still counts a turn typed between the copy and the writing of
    the corpus, which caused six false reports in December 2026.
    """
    corpus_rows = []
    written = ""
    if os.path.exists(corpus_path):
        with open(corpus_path) as fh:
            corpus_rows = [json.loads(l) for l in fh if l.strip()]
        written = datetime.datetime.fromtimestamp(
            os.path.getmtime(corpus_path), datetime.timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%S")

    def counted(row):
        typed = row["ts"][:19]
        if typed_before:
            return typed < typed_before
        return not written or typed <= written

    in_corpus = turns_by_month(r for r in corpus_rows if counted(r))

    short = []
    for source, root in (("archive", archive_root), ("live", live_root)):
        rows = [r for r in mine(root) if counted(r)]
        for month, n in turns_by_month(rows).items():
            if in_corpus.get(month, 0) < n:
                short.append((month, source, n, in_corpus.get(month, 0)))
    return sorted(short)


def default_corpus_path(env=None, home=None):
    """Where to write the corpus when the caller does not say.

    An explicit FIRST_READER_CORPUS wins, so a machine that keeps it elsewhere
    needs no flag. Otherwise it sits beside the transcript archive in the home
    directory, which a scheduled job can write and whole-disk backup covers.
    """
    env = os.environ if env is None else env
    explicit = env.get("FIRST_READER_CORPUS")
    if explicit:
        return os.path.expanduser(explicit)
    home = home or os.path.expanduser("~")
    return os.path.join(home, CORPUS_DIRNAME, "corpus.jsonl")


def main(argv=None, home=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=DEFAULT_ROOT,
                        help="transcript directory (default: %(default)s)")
    parser.add_argument("--out", help="output JSONL path (default: the corpus "
                                     "in Dropbox, or $FIRST_READER_CORPUS)")
    parser.add_argument("--since", help="keep turns on or after YYYY-MM-DD")
    parser.add_argument("--project", help="substring filter on project folder")
    parser.add_argument("--tail", type=int, default=DEFAULT_TAIL,
                        help="characters of preceding prose to keep "
                             "(default: %(default)s; 0 keeps all)")
    parser.add_argument("--check", metavar="CORPUS",
                        help="build nothing; compare CORPUS month by month "
                             "with --root (the archive) and --live, print one "
                             "line per short month, exit 1 if any")
    parser.add_argument("--live", default=DEFAULT_ROOT,
                        help="Claude Code's own transcript folder, used by "
                             "--check (default: %(default)s)")
    parser.add_argument("--typed-before", metavar="YYYY-MM-DDTHH:MM:SS",
                        help="with --check, count only turns typed before "
                             "this UTC time, such as the time the job that "
                             "built the corpus started")
    args = parser.parse_args(argv)

    if args.check:
        short = check_corpus(os.path.expanduser(args.check),
                             os.path.expanduser(args.root),
                             os.path.expanduser(args.live),
                             typed_before=args.typed_before)
        for month, source, n, found in short:
            print("%s %s %d %d" % (month, source, n, found))
        return 1 if short else 0

    out = args.out or default_corpus_path(home=home)
    parent = os.path.dirname(os.path.abspath(out))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)

    left_out = []
    rows = mine(os.path.expanduser(args.root), since=args.since,
                project=args.project, tail=args.tail, left_out=left_out)
    with open(out, "w") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")

    if not rows:
        sys.stderr.write(
            "no turns found under %s --- check the path\n" % args.root)
        return 1

    # Before the summary, which stays the last line: the nightly log is
    # where a person would look to learn that something was not kept.
    sys.stderr.write(
        "%d messages typed while Claude worked and %d dialog answers kept "
        "with the turns they were said in; %d options picked before the "
        "first typed turn of their session were left out\n"
        % (sum(len(r["typed_while_working"]) for r in rows),
           sum(len(r["dialog_answers"]) for r in rows), len(left_out)))
    chars = sum(len(r["human"]) for r in rows)
    projects = len(set(r["project"] for r in rows))
    sys.stderr.write(
        "%d turns, %s to %s, %d projects, %d characters -> %s\n"
        % (len(rows), rows[0]["ts"][:10], rows[-1]["ts"][:10], projects,
           chars, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
