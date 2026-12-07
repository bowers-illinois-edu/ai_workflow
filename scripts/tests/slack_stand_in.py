"""A stand-in for Slack, for tests: a web server on this machine that keeps
what is posted to it.

Slack's incoming webhook is a web address that accepts a POST whose body is
JSON with a "text" field and answers 200. The tests point slack_post.py and
the nightly job at this server instead, so no test can post to a real Slack
channel, and each test can read exactly what Jake would have seen there.
"""
import http.server
import json
import threading
import time


class SlackStandIn:
    """Use as `with SlackStandIn() as slack:`. slack.url is the address to
    post to. slack.payloads() lists what each post asked Slack to do, and
    slack.shown() lists the words Slack would put on Jake's screen for each.
    status is what the server answers: 200 as Slack does, or an error.
    delay is how many seconds the server waits before it answers."""

    def __init__(self, status=200, delay=0):
        self.status = status
        self.delay = delay
        self.bodies = []
        self.content_types = []
        stand_in = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                stand_in.bodies.append(self.rfile.read(n).decode("utf-8"))
                stand_in.content_types.append(self.headers.get("Content-Type") or "")
                time.sleep(stand_in.delay)
                try:
                    self.send_response(stand_in.status)
                    self.end_headers()
                    self.wfile.write(b"ok")
                except OSError:
                    pass  # the sender gave up waiting, as one test intends

            def log_message(self, *args):
                pass  # keep the test output free of request lines

        # Port 0 asks the system for any free port.
        self.server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d/services/made-up-secret" % self.server.server_port

    def payloads(self):
        return [json.loads(b) for b in self.bodies]

    def shown(self):
        """The words Slack would show for each post. Slack's documentation
        (docs.slack.dev/messaging/formatting-message-text) says it reads &,
        < and > in a message as control characters, so a sender must write
        them as &amp;, &lt; and &gt;, and Slack turns exactly those three
        back when it shows the message. This does the same."""
        out = []
        for p in self.payloads():
            text = p["text"]
            for entity, char in (("&lt;", "<"), ("&gt;", ">"), ("&amp;", "&")):
                text = text.replace(entity, char)
            out.append(text)
        return out

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


def closed_port_url():
    """An address on this machine where nothing is listening, for the tests
    of what happens when Slack cannot be reached."""
    server = http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
    port = server.server_port
    server.server_close()
    return "http://127.0.0.1:%d/services/made-up-secret" % port
