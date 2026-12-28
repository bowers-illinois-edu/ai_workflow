# Test runner for the bundled scripts and the packaging around them. Each
# suite is stdlib-only (unittest) and offline, so `make test` runs on a bare
# python3 with no third-party dependencies and no network.
#
# `make check-claude-app` is separate because it reads the git log rather than
# running offline: it reports whether CLAUDE.md or CLAUDE_CODING.md has moved
# since each claude_app block was last synced by hand.

PYTHON ?= python3

.PHONY: test test-verify-citations test-style-audit test-style-gate test-coauthor-check test-audit-guard test-first-reader test-skill-registry test-reading-experiment test-archive test-claude-app test-chatgpt-plugin test-install-links test-build-agents-md test-plugins test-plugin-rules-hook test-codex-hooks test-today test-review test-opencode test-monthly-check check-claude-app codex agents-md plugins app-skills archive install install-dry-run install-archive-agent uninstall-archive-agent

test: test-verify-citations test-style-audit test-style-gate test-coauthor-check test-audit-guard test-first-reader test-skill-registry test-reading-experiment test-archive test-claude-app test-chatgpt-plugin test-install-links test-build-agents-md test-plugins test-plugin-rules-hook test-codex-hooks test-today test-review test-opencode test-monthly-check

test-verify-citations:
	$(PYTHON) skills/verify-citations/tests/test_verify_bib.py

test-style-audit:
	$(PYTHON) skills/style-audit/tests/test_style_scan.py

test-style-gate:
	$(PYTHON) skills/style-audit/tests/test_style_gate.py
	$(PYTHON) skills/style-audit/tests/test_style_gate_private.py
	$(PYTHON) skills/style-audit/tests/test_style_gate_outside_claude_code.py
	$(PYTHON) skills/style-audit/tests/test_style_gate_said_during_a_turn.py

# The short check of a draft against one named reader, which may only cut
# or replace.
test-coauthor-check:
	$(PYTHON) skills/style-audit/tests/test_coauthor_check.py
	$(PYTHON) skills/style-audit/tests/test_coauthor_check_which_model.py

# The Stop hook that keeps a turn from ending until the style audit has run
# on every document saved in it.
test-audit-guard:
	$(PYTHON) skills/style-audit/tests/test_audit_guard.py

test-first-reader:
	$(PYTHON) skills/first-reader/tests/test_mine_transcripts.py
	$(PYTHON) skills/first-reader/tests/test_mine_said_during_a_turn.py
	$(PYTHON) skills/first-reader/tests/test_check_turn_typed_during_job.py
	$(PYTHON) skills/first-reader/tests/test_mine_all_and_only_his_words.py

# Every skill has to be listed in CLAUDE.md and in the README install loop,
# or it loads only when someone names it by hand.
test-skill-registry:
	$(PYTHON) scripts/tests/test_skill_registry.py

# The randomized reading experiment: assignment must be reproducible from a
# seed and written before any text changes, and a dropped stop must raise.
test-reading-experiment:
	$(PYTHON) scripts/reading_experiment/tests/test_rewrap.py
	$(PYTHON) scripts/reading_experiment/tests/test_pool.py
	$(PYTHON) scripts/reading_experiment/tests/test_assign.py
	$(PYTHON) scripts/reading_experiment/tests/test_score.py

# The daily job must keep a turn in the corpus after Claude Code deletes the
# session it came from, so its test runs the real script under a temporary HOME.
test-archive:
	$(PYTHON) scripts/tests/test_archive_transcripts.py
	$(PYTHON) scripts/tests/test_daily_archive.py
	$(PYTHON) scripts/tests/test_daily_archive_turn_during_run.py
	$(PYTHON) scripts/tests/test_slack_post.py

test-claude-app:
	$(PYTHON) scripts/tests/test_check_claude_app.py

test-chatgpt-plugin:
	$(PYTHON) scripts/tests/test_chatgpt_plugin.py

test-install-links:
	$(PYTHON) scripts/tests/test_install_links.py

test-build-agents-md:
	$(PYTHON) scripts/tests/test_build_agents_md.py

test-plugins:
	$(PYTHON) scripts/tests/test_plugins_self_contained.py

test-codex-hooks:
	$(PYTHON) scripts/tests/test_codex_hooks.py

# The `today` skill's script: active projects under ~/repos, closest to
# completion first, read from the header of each HANDOFF.md. The suite pins the
# order, the deadline column that never shows an overdue count, and errors that
# are not empty tables.
test-today:
	$(PYTHON) skills/today/tests/test_today.py

# review.py: one next action for work owed to others, earliest due date first,
# and a `done` that refuses to close a step nobody was shown.
test-review:
	$(PYTHON) review/tests/test_review.py
	$(PYTHON) review/tests/test_review_note.py

# monthly_check.py reports Jake's stop share and the two script-checked rules
# by month and model. The tests of its stop rule on Jake's real messages are
# in the private repository, because this one is public.
test-monthly-check:
	$(PYTHON) scripts/tests/test_monthly_check.py
	$(PYTHON) scripts/tests/test_new_model_notice.py

# lumen_refresh.py updates the Lumen model list before opencode starts. It
# must keep every reply limit at or below 32768 and leave the file alone
# when anything goes wrong.
test-opencode:
	$(PYTHON) opencode/tests/test_lumen_refresh.py

# The Claude Code plugin's SessionStart hook prints a copy of CLAUDE_CODING.md,
# and the plugin's bowers-prose skill copies the app skill's body.
test-plugin-rules-hook:
	$(PYTHON) scripts/tests/test_plugin_rules_hook.py

check-claude-app:
	$(PYTHON) scripts/check_claude_app.py

# Codex reads one AGENTS.md and follows no import lines, so it gets CLAUDE.md
# with the two files CLAUDE.md imports written out in place. The built file is
# tracked, and test-build-agents-md fails when it is behind its sources.
agents-md:
	$(PYTHON) scripts/build_agents_md.py

# The one command to run after editing CLAUDE.md, CLAUDE_CODING.md, or
# CLAUDE_WRITING_STANCE.md. It rebuilds the file Codex reads and the copies in
# the plugins, then runs the tests, some of which fail when a copy is behind.
codex:
	$(MAKE) agents-md
	$(MAKE) plugins
	$(MAKE) test

# The plugin directories hold the real files, because Codex and ChatGPT copy a
# plugin directory without following symlinks. Two directories have to exist
# in both plugins, the math references and the style-audit scripts. The Claude
# Code plugin holds the originals and the app plugin holds copies; this target
# refreshes the copies, and test-plugins fails when they differ. The Claude
# Code plugin also carries a copy of CLAUDE_CODING.md for its SessionStart
# hook, refreshed by build_plugin_rules.py and checked by test-plugin-rules-hook.
plugins:
	$(PYTHON) scripts/build_plugin_rules.py
	rsync -a --delete --exclude __pycache__ --exclude .DS_Store \
	    plugins/ai-workflow/skills/math/references/ \
	    plugins/ai-workflow-app/skills/math/references/
	rsync -a --delete --exclude __pycache__ --exclude .DS_Store \
	    plugins/ai-workflow/skills/style-audit/scripts/ \
	    plugins/ai-workflow-app/skills/style-audit/scripts/

# The Claude app takes a skill as a zipped folder whose root is the folder
# itself. `zip` does that directly, so this needs no script and no tests. The
# zip is built from the plugin directory, where the files live; the output
# path is absolute because the shell's `cd` through a symlink and the kernel's
# idea of `..` disagree.
app-skills: plugins
	rm -rf claude_app/dist && mkdir -p claude_app/dist
	cd plugins/ai-workflow-app/skills && for s in */; do zip -qr "$(CURDIR)/claude_app/dist/$${s%/}.zip" "$${s%/}" -x '*__pycache__*' -x '*.DS_Store'; done
	@ls -l claude_app/dist

# The transcripts in ~/.claude/projects are the source the corpus and the
# first-reader persona both derive from, and Claude Code prunes them on its own
# schedule. Backblaze mirrors the disk but drops what the disk drops, so this
# archive is additive: it never deletes, and a pruned session survives in it.
# `archive` also refreshes the corpus, which costs about a second.
archive:
	./scripts/daily_archive.sh && tail -2 ~/Library/Logs/claude-archive.log

# Claude Code reads ~/.claude and Codex reads ~/.codex; this repository lives
# somewhere else. On a new machine `make install` is the one command that
# connects them. It never touches a link pointing outside this repository, it
# stops rather than replace a real file, and in Codex's hooks.json it replaces
# only the style gate's hooks and keeps the hooks other tools added, so it is
# safe to run on a machine that is already set up. `make
# install-dry-run` reports what it would do and changes nothing. The Codex
# links go in only when ~/.codex exists.
install: agents-md
	$(PYTHON) scripts/install_links.py --codex-hooks

install-dry-run:
	$(PYTHON) scripts/install_links.py --codex-hooks --dry-run

install-archive-agent:
	@mkdir -p ~/Library/LaunchAgents
	@sed -e 's|__REPO__|$(CURDIR)|g' -e 's|__HOME__|$(HOME)|g' \
	    scripts/com.jake.claude-archive.plist \
	    > ~/Library/LaunchAgents/com.jake.claude-archive.plist
	@launchctl unload ~/Library/LaunchAgents/com.jake.claude-archive.plist 2>/dev/null || true
	launchctl load ~/Library/LaunchAgents/com.jake.claude-archive.plist
	@echo "installed: runs daily at 09:30, logs to ~/Library/Logs/claude-archive.log"

uninstall-archive-agent:
	launchctl unload ~/Library/LaunchAgents/com.jake.claude-archive.plist
	rm -f ~/Library/LaunchAgents/com.jake.claude-archive.plist
