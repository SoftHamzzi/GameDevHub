"""Stand-in hubs for the scenarios: `python fake_hub.py PORT[:REVIEWS] ...`."""
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Hub(BaseHTTPRequestHandler):
    def do_GET(self):
        items = [
            {"asset_id": f"Art/Chair {n}", "name": f"Chair {n}", "request_summary": "Check the colour", "inbox_state": "waiting"}
            for n in range(1, self.server.reviews + 1)
        ]
        body = json.dumps({"badge_count": self.server.reviews, "items": items}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


for spec in sys.argv[1:]:
    port, _, reviews = spec.partition(":")
    server = ThreadingHTTPServer(("127.0.0.1", int(port)), Hub)
    server.reviews = int(reviews or 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
# A scenario leaves this running in its pane; never outlive the test run.
time.sleep(600)
