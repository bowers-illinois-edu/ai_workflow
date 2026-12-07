#!/usr/bin/env python3
"""Tell Jake when a new Claude model has written enough replies to judge.

On 2026-11-19 Jake decided that whenever a new Claude model starts writing
his replies, Claude should check whether he stops more often on the new
model's replies than on the old model's. monthly_check.py makes that check,
but it can judge a model only once the model has written 435 replies with
prose. Nothing ran the report, so on 2026-12-07 Jake asked to be told when
it is time. The nightly archive job (daily_archive.sh) runs this script after
rebuilding the corpus and passes on whatever it prints.

The script keeps a file of the models it has already announced, one name
per line, so each model is announced once. On the first run that file does
not exist yet. The models that already have 435 replies then were in use
before this script existed, so the first run writes them down and prints
nothing.

Usage: new_model_notice.py --corpus PATH --announced PATH
"""
import argparse
import json
import os
import sys

# Import the report's own counting rules, so that the notice and the report
# cannot disagree about when a model has enough replies.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from monthly_check import _first_seen, _has_prose, predecessor  # noqa: E402

# The number of replies the report's doubling rule needs from a new model.
# It is the default of monthly_check.doubling_check; see the memo there.
ENOUGH = 435


def _is_model(name):
    # Rows with an empty name, or "<synthetic>" for Claude Code's own
    # messages, were not written by a model that writes Jake's replies.
    return name.startswith("claude-")


def models_ready(rows, announced):
    """Models with at least ENOUGH replies with prose, not yet announced."""
    counts = {}
    for r in rows:
        m = r.get("model") or ""
        if _is_model(m) and _has_prose(r):
            counts[m] = counts.get(m, 0) + 1
    return sorted(m for m, n in counts.items()
                  if n >= ENOUGH and m not in announced)


def notice(rows, model, corpus):
    old = predecessor(rows, model)
    if old:
        compare = "The report compares it with %s, the model it replaced." % old
    else:
        compare = ("The report has no earlier model of its family to compare "
                   "it with, so it will print only the counts for %s." % model)
    # The report compares only the models that first appeared in the month
    # it is given, so the command names the month of this model's first reply.
    month = _first_seen(rows)[model][:7]
    return ("%s has now written %d of your replies. %s To run the report:\n"
            "    cd ~/repos/ai_workflow && python3 scripts/monthly_check.py "
            "--corpus %s --month %s" % (model, ENOUGH, compare, corpus, month))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--announced", required=True)
    a = ap.parse_args(argv)
    if not os.path.exists(a.corpus):
        print("new_model_notice: no corpus at %s" % a.corpus, file=sys.stderr)
        return 1
    with open(a.corpus) as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    first_run = not os.path.exists(a.announced)
    announced = set()
    if not first_run:
        with open(a.announced) as fh:
            announced = set(fh.read().split())
    ready = models_ready(rows, announced)
    if not first_run:
        for m in ready:
            print(notice(rows, m, a.corpus))
    with open(a.announced, "a") as fh:
        for m in ready:
            fh.write(m + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
