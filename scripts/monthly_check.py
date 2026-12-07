#!/usr/bin/env python3
"""Monthly report on whether Jake's rule files still work as models change.

The standard is in memo_prompt_drift_check_2026-11-19.md (private
repository). The report reads corpus.jsonl, where each row pairs one
assistant reply with the next thing Jake typed, and counts by month and by
the model that wrote the reply:

  * stops: replies Jake answered by saying he could not read or follow them;
  * replies with a character outside printable ASCII; and
  * replies with a paragraph that opens in bold.

It also applies the doubling rule to any model new this month and prints 20
of the month's stops for someone to check by hand, because the stop rule
makes mistakes no test has seen.

The stop rule, is_stop, is shared with the stop predictor in
ai_workflow_private/stop_predictor, so the two count the same thing.

The example messages in this file and in its tests are made up. Jake did
not type them. This repository is public, so the tests on his real messages
are in ai_workflow_private/stop_predictor/tests/.

Usage: monthly_check.py --corpus PATH [--month YYYY-MM]
"""
import argparse
import json
import os
import random
import re
import sys
from collections import defaultdict

# ---------------------------------------------------------------- stops

# Each family is a way Jake says he could not read a reply. The first list
# is the one the stop share used from September; the rest were added on
# 2026-11-23, because Jake often stops without quoting the words that
# stopped him. On that day's corpus the first list found 367 stops, the list
# plus the quoted questions below found 471, and all of these find 643.
_STOP_FAMILIES = [
    # Plain statements that he could not read it.
    r"\b(?:don'?t|do not) understand",
    r"\bI'?m confused|\bI am confused|\bconfus(?:ed|ing)\b",
    r"\btoo long\b",
    r"\b(?:doesn'?t|does not) make sense",
    r"\bI'?m lost\b|\bnot clear\b",
    r"\bI (?:can'?t|cannot) follow|\bhard to (?:read|follow|understand)",
    r"\bwhat do you mean\b",
    # He asks what something means or refers to.
    r"\bwhat (?:does|do) .{1,120}?\b(?:mean|refer to)\b",
    r"\brefer to something clear",
    # He does not know what was meant, quoted or not.
    r"\b(?:not sure|don'?t know|do not know|no idea|unclear) (?:what|why) "
    r"(?:you|it|this|that|they|them|these|those|[\"'])",
    r"\b(?:not sure|don'?t know|do not know|no idea) what .{0,80}?"
    r"\b(?:means?|meant|refers? to|referring to)\b",
    r"\bwhat are you (?:talking|asking|referring)",
    # Too much text.
    r"\btoo much text|\ba lot of text|\bdrowning me|\boverwhelm"
    r"|\bglazing over|\btoo dense|\bmound of text|\bwall of text",
    # He stopped reading.
    r"\bstopped reading|\bstop reading|\bthis stopped me|\bI'?ll stop there"
    r"|\bI stopped(?:\.|$| at\b)",
    # He asks for plain language or calls the writing bad.
    r"\bplain language please|\bless jargon|\bcryptic|\bterrible"
    r"|\bneeds a (?:full )?style.audit|\brewrite your (?:last )?(?:message|response)"
    r"|\bbe concise and (?:clear|direct)",
    # He cannot tell what decision is wanted.
    r"\bnot sure what (?:decision|decisions|to do with)"
    r"|\bwhat (?:decision|decisions) you need",
]

# A question about a phrase he quotes from the reply, such as the made-up
# "What is a 'folded block'?". A single quote counts only when no letter
# touches it on the outside, so the apostrophes in "What's" and "don't" are
# not quotes.
_QUOTED_QUESTION = (
    r"\b(?:what|how|why|which|who)\b[^?]{0,120}?"
    r"(?:[\"\u201c][^\"\u201d]{2,80}[\"\u201d]"
    r"|(?<![A-Za-z])['\u2018][^'\u2019]{2,80}['\u2019](?![A-Za-z]))"
    r"[^?]{0,120}\?"
)

# Messages that use a stop's words for another purpose.
_NOT_STOP = [
    r"\bspawn\b|\bsubagent\b|\bagent to\b",
    r"\bwhat is next\b|\bwhat (?:should|do) (?:I|we) do next",
]

_stop_re = re.compile("|".join(_STOP_FAMILIES + [_QUOTED_QUESTION]),
                      re.IGNORECASE | re.MULTILINE)
_not_stop_re = re.compile("|".join(_NOT_STOP), re.IGNORECASE)


def is_stop(text):
    """True when Jake's message says he could not read the reply above it."""
    text = text or ""
    if _not_stop_re.search(text):
        return False
    return bool(_stop_re.search(text))


# ------------------------------------------------- script-checked rules

_FENCE = re.compile(r"^```.*?^```[^\n]*$", re.MULTILINE | re.DOTALL)


def _prose(text):
    """The reply with fenced code removed; CLAUDE.md exempts code."""
    return _FENCE.sub("", text or "")


def breaks_ascii(text):
    return any(ord(c) > 126 for c in _prose(text))


def opens_in_bold(text):
    """True when some paragraph begins with bold. A bold label on a list
    item begins with "-" or a number, so it does not count."""
    for para in re.split(r"\n\s*\n", _prose(text)):
        if para.lstrip().startswith("**"):
            return True
    return False


# ------------------------------------------------------------- counting

def _has_prose(r):
    return bool((r.get("assistant") or "").strip())


def table(rows):
    out = {}
    for r in rows:
        if not _has_prose(r):
            continue
        key = (r["ts"][:7], r.get("model") or "")
        cell = out.setdefault(key, {"replies": 0, "stops": 0,
                                    "non_ascii": 0, "bold": 0})
        cell["replies"] += 1
        cell["stops"] += int(is_stop(r.get("human")))
        cell["non_ascii"] += int(breaks_ascii(r["assistant"]))
        cell["bold"] += int(opens_in_bold(r["assistant"]))
    return out


def _first_seen(rows):
    first = {}
    for r in sorted(rows, key=lambda r: r["ts"]):
        m = r.get("model")
        if m and m not in first:
            first[m] = r["ts"]
    return first


def new_models(rows, month):
    return sorted(m for m, ts in _first_seen(rows).items()
                  if ts.startswith(month))


def _family(model):
    # "claude-opus-5-5" -> "opus"
    parts = model.split("-")
    return parts[1] if len(parts) > 1 else model


def predecessor(rows, model):
    """The model of the same family last used before this one first was."""
    start = _first_seen(rows).get(model)
    if start is None:
        return None
    best, best_ts = None, ""
    for r in rows:
        m = r.get("model")
        if (m and m != model and _family(m) == _family(model)
                and r["ts"] < start and r["ts"] > best_ts):
            best, best_ts = m, r["ts"]
    return best


def doubling_check(rows, model, n=435):
    """A new model's stop share over its first n replies must not be double
    its predecessor's over the predecessor's last n."""
    old_model = predecessor(rows, model)
    prose = sorted((r for r in rows if _has_prose(r)), key=lambda r: r["ts"])
    new = [r for r in prose if r.get("model") == model][:n]
    old = [r for r in prose if r.get("model") == old_model][-n:] if old_model else []
    new_stops = sum(is_stop(r.get("human")) for r in new)
    old_stops = sum(is_stop(r.get("human")) for r in old)
    enough = len(new) >= n and len(old) >= n
    flag = enough and new_stops / len(new) >= 2 * old_stops / len(old)
    return {"model": model, "predecessor": old_model,
            "new_replies": len(new), "new_stops": new_stops,
            "old_replies": len(old), "old_stops": old_stops,
            "enough": enough, "flag": flag}


def stop_sample(rows, month, k=20):
    stops = sorted((r for r in rows if _has_prose(r) and r["ts"].startswith(month)
                    and is_stop(r.get("human"))), key=lambda r: r["ts"])
    if len(stops) <= k:
        return stops
    # Seeded by the month, so everyone checking one report reads the same 20.
    return sorted(random.Random(month).sample(stops, k), key=lambda r: r["ts"])


# --------------------------------------------------------------- report

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--month", help="YYYY-MM; default the latest in the corpus")
    a = ap.parse_args(argv)
    with open(a.corpus) as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    if not rows:
        print("monthly_check: the corpus is empty, so there is nothing to "
              "report.", file=sys.stderr)
        return 1
    month = a.month or max(r["ts"][:7] for r in rows)
    cells = {k: v for k, v in table(rows).items() if k[0] == month}
    print(f"Month {month}")
    for (_, model), c in sorted(cells.items()):
        n = c["replies"]
        print(f"  {model or 'unknown model'}: {n} replies")
        print(f"    stops: {c['stops']} of {n}")
        for name, key in (("non-ASCII", "non_ascii"), ("bold opener", "bold")):
            flag = "  OVER 5 PERCENT" if c[key] >= 0.05 * n else ""
            print(f"    {name}: {c[key]} of {n}{flag}")
    for m in new_models(rows, month):
        d = doubling_check(rows, m)
        print(f"  New model {m}, replacing {d['predecessor']}: "
              f"{d['new_stops']} stops in its first {d['new_replies']} replies, "
              f"{d['old_stops']} in the predecessor's last {d['old_replies']}.")
        if not d["enough"]:
            print("    Too few replies yet to apply the doubling rule.")
        elif d["flag"]:
            print("    FLAG: the stop share at least doubled.")
    print("  Stops to check by hand:")
    for r in stop_sample(rows, month):
        print(f"    {r['ts'][:10]}  {(r.get('human') or '')[:160]!r}")
    # The nightly job leaves this file when a new model has enough replies to
    # judge, and the today skill shows it until the report has been run.
    notice = os.path.join(os.path.dirname(os.path.abspath(a.corpus)),
                          "new_model_notice.txt")
    if os.path.exists(notice):
        os.remove(notice)
    return 0


if __name__ == "__main__":
    sys.exit(main())
