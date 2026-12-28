#!/usr/bin/env python3
"""A short check of a draft against one named reader.

    python3 coauthor_check.py DRAFT [--job "what the reader does with it"]
        [--pages N] [--reader FILE] [--model NAME]

Why this exists. On 2026-12-13 the two checks Jake already had both made a
decision memo worse. The first-reader agent took 15 minutes. The second
reader of style_gate.py sees only the last four messages, so it reported
ordinary terms as undefined, and each fix made the draft longer and simpler:
a summary grew from two pages to three in two runs, and Jake, a co-author,
was told that a p-value is "a count". Neither check can say that a sentence
is unnecessary or written below the reader's level.

So this check is one model call with no tools, and it differs from the
gate's reader in three ways. It is told who the reader is and what he knows.
It asks first which sentences he could not use. And it may propose only a
deletion or a replacement of about the same length: keep_findings() drops
any fix that adds text, whatever the model was told.

Which company's model reads the draft depends on the program that runs this
script. Claude Code gets Claude. Codex gets an OpenAI model, because Jake
does not want Codex to call Claude (2026-12-27). Anywhere else no model reads
the draft, because an open-weight model must not call a model in the cloud
(2026-10-28). Codex blocks the network for the commands it runs, so there the
script works only when it is approved to run outside Codex's sandbox.
"""
import json
import os
import re
import subprocess
import sys
import time

DEFAULT_READER = os.path.expanduser("~/.claude/coauthor_reader.md")
DEFAULT_MODEL = "sonnet"  # for Claude; Codex uses its own default
# The variables by which each program marks the shells it starts.
CLAUDE_CODE_MARK = "CLAUDECODE"
CODEX_MARK = "CODEX_THREAD_ID"
NO_MODEL = ("No model read this draft. This shell belongs to neither Claude "
            "Code nor Codex, and an open-weight model must not send a draft "
            "to a model in the cloud.")
TIMEOUT = 240
# The same mark style_gate.py sets, so that this call's own Stop hook does
# not log its output as one more unchecked reply.
READER_MARK = "STYLE_GATE_READER"
# A replacement may be this many words longer than the text it replaces.
# Enough to swap a term for the plain statement of its content, and too
# few to add a sentence.
EXTRA_WORDS = 12
WORDS_PER_PAGE = 450
QUESTIONS = {
    1: "He could not use this for the job",
    2: "A thing does a person's verb",
    3: "A word he does not know, or a known thing renamed",
    4: "A choice or a number with no reason given",
    5: "Two points run together in one sentence",
}


def squeeze(text):
    """Text with every run of whitespace as one space, so that a quote is
    found whatever the line breaks."""
    return re.sub(r"\s+", " ", text or "").strip()


def find_point(start):
    """The nearest POINT.md at or above the draft's folder, or ''."""
    folder = os.path.abspath(start)
    while True:
        path = os.path.join(folder, "POINT.md")
        if os.path.exists(path):
            with open(path) as handle:
                return handle.read()
        parent = os.path.dirname(folder)
        if parent == folder:
            return ""
        folder = parent


def build_prompt(draft, reader, point, job, pages):
    words = len(draft.split())
    return "\n".join([
        "You are checking a draft before its reader sees it. Read it once,",
        "top to bottom, as the reader described here would.",
        "",
        "THE READER", reader.strip(), "",
        "WHAT THE PROJECT IS FOR", point.strip() or "(no POINT.md found)", "",
        "WHAT THE READER DOES WITH THIS DRAFT", job, "",
        "LENGTH", "The limit is %d pages, about %d words. The draft has %d "
        "words." % (pages, pages * WORDS_PER_PAGE, words), "",
        "Answer five questions, in this order. For each finding, write in",
        "'why' the question the reader would ask, in his own manner.",
        "1. Which sentences or passages could the reader not use for what he",
        "   does with the draft? Look for details that do not bear on it,",
        "   for restatements, and for explanations of what he already knows.",
        "   If the draft is over the length limit, find enough to cut.",
        "2. In which sentences is the subject of an action verb a thing, when",
        "   a person or the software did the action?",
        "3. Which words would the reader not know, and which words rename",
        "   something he knows under its usual name?",
        "4. Where would he ask why: an example, a number, or a choice (why",
        "   this degree, why this case) whose reason the draft does not give?",
        "   The fix gives the reason in a clause, or is DELETE.",
        "5. Which sentences run two points together, joined by ', and' or a",
        "   semicolon? The fix is the same words as two sentences.",
        "",
        "Rules. Quote the draft exactly, as little of it as carries the",
        "fault. The fix is the word DELETE or a replacement for the quoted",
        "text. A replacement may be at most %d words longer than the quote."
        % EXTRA_WORDS,
        "Never propose adding a sentence, a definition in a new sentence, or",
        "a derivation. If the only fix would be to add, propose DELETE or",
        "leave the finding out. List only faults: never list a passage to",
        "say that it is acceptable. Report at most 25 findings.",
        "",
        "Reply with a JSON array and nothing else. Each item is",
        '{"q": 1 to 5, "quote": "...", "why": "his question", '
        '"fix": "DELETE" or "replacement"}.',
        "",
        "THE DRAFT", draft,
    ])


def which_program(environ):
    """The program whose model reads the draft: "codex", "claude", or None.

    Codex is asked about first. When both marks are set we cannot tell which
    program started the other, and this order never sends a draft from Codex
    to Claude."""
    if environ.get(CODEX_MARK):
        return "codex"
    if environ.get(CLAUDE_CODE_MARK) == "1":
        return "claude"
    return None


def reader_command(program, model=None):
    """The command that reads a prompt on stdin and prints one answer. It
    saves no session, because the draft is private."""
    if program == "claude":
        return ["claude", "-p", "--model", model or DEFAULT_MODEL,
                "--no-session-persistence",
                "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}']
    # `codex exec` starts an agent, so it gets a read-only sandbox. Jake's
    # settings and his AGENTS.md are left out: they carry plugins and tell an
    # assistant how to work, and this one only answers a question.
    command = ["codex", "exec", "--ephemeral", "--skip-git-repo-check",
               "--ignore-user-config", "--sandbox", "read-only",
               "-c", "project_doc_max_bytes=0"]
    if model:
        command += ["--model", model]
    return command + ["-"]


def call_model(prompt, program="claude", model=None):
    """One call to the program's own model. Raises OSError on any failure
    and never tries the other company's model."""
    env = dict(os.environ, **{READER_MARK: "1"})
    # A new session so that a timeout can kill the helpers too
    # (see call_reader in style_gate.py).
    proc = subprocess.Popen(
        reader_command(program, model),
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, start_new_session=True, env=env)
    try:
        out, err = proc.communicate(prompt, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, 9)
        except OSError:
            pass
        raise OSError("the model took longer than %d seconds" % TIMEOUT)
    if proc.returncode != 0:
        raise OSError(err.strip()[-200:] or "%s failed" % program)
    return out


def parse_findings(raw):
    """The JSON array in the model's output, or None."""
    match = re.search(r"\[.*\]", raw or "", re.S)
    if not match:
        return None
    try:
        parsed = json.loads(match.group(0))
    except ValueError:
        return None
    return parsed if isinstance(parsed, list) else None


def keep_findings(findings, draft):
    """Split findings into those the check passes on and those it drops,
    each dropped one with its reason. The model is told the rules, and this
    function enforces them, because a reader model asked to shorten still
    proposes additions some of the time."""
    flat = squeeze(draft)
    kept, dropped = [], []
    for item in findings:
        if not isinstance(item, dict):
            continue
        quote = squeeze(item.get("quote", ""))
        fix = squeeze(item.get("fix", ""))
        if item.get("q") not in QUESTIONS or not quote or not fix:
            dropped.append((item, "not in the form asked for"))
        elif quote not in flat:
            dropped.append((item, "quote not in the draft"))
        elif (fix != "DELETE"
              and len(fix.split()) > len(quote.split()) + EXTRA_WORDS):
            dropped.append((item, "the fix adds text"))
        else:
            kept.append(dict(item, quote=quote, fix=fix))
    return kept, dropped


def report(kept, dropped, draft, pages, seconds):
    words = len(draft.split())
    lines = ["%d words, limit about %d (%d pages). Checked in %d seconds."
             % (words, pages * WORDS_PER_PAGE, pages, seconds)]
    for q in sorted(QUESTIONS):
        items = [f for f in kept if f["q"] == q]
        lines.append("")
        lines.append("%d. %s: %d" % (q, QUESTIONS[q], len(items)))
        for f in items:
            lines.append('  "%s"' % f["quote"])
            lines.append("      why: %s" % squeeze(f.get("why", "")))
            lines.append("      fix: %s" % f["fix"])
    if dropped:
        lines.append("")
        lines.append("Dropped %d findings: %s." % (
            len(dropped),
            ", ".join(sorted(set(reason for _, reason in dropped)))))
    return "\n".join(lines)


def option(argv, name, default):
    return argv[argv.index(name) + 1] if name in argv else default


def main(argv):
    if not argv or argv[0].startswith("--"):
        print(__doc__)
        return 2
    program = which_program(os.environ)
    if program is None:
        print(NO_MODEL)
        return 1
    path = argv[0]
    with open(path) as handle:
        draft = handle.read()
    with open(option(argv, "--reader", DEFAULT_READER)) as handle:
        reader = handle.read()
    pages = int(option(argv, "--pages", "2"))
    job = option(argv, "--job", "He reads it once and makes the decision "
                 "that the draft asks for at its end.")
    prompt = build_prompt(draft, reader, find_point(os.path.dirname(path)),
                          job, pages)
    started = time.time()
    try:
        raw = call_model(prompt, program, option(argv, "--model", None))
    except OSError as error:
        # Said in words, so that a failed call is not taken for a draft
        # with no faults.
        print("No model read this draft. The call to %s failed: %s"
              % (program, error))
        return 1
    findings = parse_findings(raw)
    seconds = time.time() - started
    if findings is None:
        print("The model returned no list of findings.")
        return 1
    kept, dropped = keep_findings(findings, draft)
    print(report(kept, dropped, draft, pages, seconds))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
