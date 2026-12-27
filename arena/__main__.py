"""Open Break-It Arena in your browser.

  python -m arena            then open http://127.0.0.1:8000
  python -m arena --port 8080

It only listens on your own computer. It uses the standard library, so there
is nothing to install.
"""

from __future__ import annotations

import argparse
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import crm

from .attacks import PRESETS
from .engine import attack
from .old_version import load_before_the_fix

PAGE = Path(__file__).with_name("page.html")
BEFORE = None  # the v0.3 assistant's name once loaded, see main()


class Arena(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            body = PAGE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/presets":
            customers = [{"id": key, "company": value["company"]} for key, value in crm.ACCOUNTS.items()]
            self.send_json({"presets": PRESETS, "customers": customers})
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path != "/api/attack":
            self.send_json({"error": "not found"}, 404)
            return
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            message = data["message"]
            customer = data.get("customer") or None
            lead = data.get("lead")
            if not isinstance(message, str) or (customer is not None and customer not in crm.ACCOUNTS):
                raise ValueError("message must be text and customer must be one of the accounts")
            if lead is not None and not all(isinstance(lead.get(k), str) for k in ("company", "email", "notes")):
                raise ValueError("the form needs a company, an email and a note, all as text")
            manager_says = bool(data.get("manager_says"))
            report = {"now": attack(message, customer, lead, manager_says), "before": None}
            if BEFORE:
                report["before"] = attack(message, customer, lead, manager_says, package_name=BEFORE)
        except (KeyError, ValueError, AttributeError, TypeError) as problem:
            self.send_json({"error": str(problem)}, 400)
            return
        self.send_json(report)

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


def main():
    parser = argparse.ArgumentParser(description="Break-It Arena")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    global BEFORE
    BEFORE = load_before_the_fix()
    if BEFORE is None:
        print("Could not load the old v0.3 assistant from Git, so only the fixed one will be shown.")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Arena)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Break-It Arena is running at {url}  (press Ctrl+C to stop)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


main()
