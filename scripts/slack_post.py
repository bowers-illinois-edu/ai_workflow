#!/usr/bin/env python3
"""Post one message to the Slack channel Jake reads when he chooses.

The nightly archive job (daily_archive.sh) has two things to tell Jake: that
the corpus is missing turns for some month, and that a new Claude model has
written enough replies to judge. On 2026-12-07 he asked for these in Slack
instead of on his desktop. Slack accepts a post from a script at an incoming
webhook, a web address tied to one channel. Anyone who has the address can
post to that channel, so it is kept in a file outside every repository, and
this script never prints it.

The exit status is the answer the job needs: 0 when Slack accepted the
message, 1 when it did not, for whatever reason. The job then tells Jake
another way.

Usage: slack_post.py [--webhook-file PATH] [--timeout SECONDS] MESSAGE
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_FILE = "~/.config/claude_archive/slack_webhook"


def read_address(path):
    """The address in the file, or None when the file is missing or does not
    hold one web address and nothing else."""
    try:
        with open(os.path.expanduser(path)) as fh:
            words = fh.read().split()
    except OSError:
        return None
    if len(words) == 1 and words[0].startswith(("https://", "http://")):
        return words[0]
    return None


def payload(message):
    """What to send so that Slack shows the message as written.

    Slack reads &, < and > as control characters, so its documentation says
    to send them as these three entities and no others. "mrkdwn": false
    turns off Slack's formatting, which would otherwise read the "_" in a
    file name as italics and "~" as strikethrough and so damage a command
    Jake means to copy.
    """
    text = (message.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))
    return {"text": text, "mrkdwn": False}


def post(address, message, timeout):
    """True when Slack answered 200. The reason for a failure is returned as
    words that never include the address."""
    request = urllib.request.Request(
        address, data=json.dumps(payload(message)).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            if answer.status == 200:
                return True, ""
            return False, "Slack answered %d" % answer.status
    except urllib.error.HTTPError as e:
        return False, "Slack answered %d" % e.code
    except (urllib.error.URLError, OSError, ValueError) as e:
        # The exception's own text can quote the address, so name its kind.
        return False, "Slack could not be reached (%s)" % type(e).__name__


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--webhook-file", default=DEFAULT_FILE)
    ap.add_argument("--timeout", type=float, default=15,
                    help="seconds to wait for Slack before giving up")
    ap.add_argument("message")
    a = ap.parse_args(argv)
    if not a.message.strip():
        print("slack_post: the message is empty, so nothing was posted.",
              file=sys.stderr)
        return 1
    address = read_address(a.webhook_file)
    if address is None:
        print("slack_post: %s is missing or does not hold one web address."
              % a.webhook_file, file=sys.stderr)
        return 1
    ok, why = post(address, a.message, a.timeout)
    if not ok:
        print("slack_post: the message was not posted: %s." % why,
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
