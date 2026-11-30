"""Serve the browser view locally; conversion still uses the team's pipeline."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
import webbrowser

from .cnf_validator import derives_epsilon
from .grammar_io import format_rule
from .gui_support import explain_input_error
from .lecture import dumps_lecture, loads_lecture
from .model import GrammarError
from .pipeline import run_pipeline


WEB_ROOT = Path(__file__).resolve().parents[1] / "web"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/assets/app.js": ("assets/app.js", "text/javascript; charset=utf-8"),
}
EXPLANATIONS = {
    "original": "Your original grammar, before any rules change.",
    "remove_epsilon": "Omit nullable occurrences. Keep the empty word only at the start when needed.",
    "remove_units": "Follow unit chains and copy their non-unit rules, including through cycles.",
    "remove_useless": "Keep productive variables first, then symbols reachable from the start.",
    "replace_terminals": "Give terminals in longer rules their own variables. Reuse each terminal helper.",
    "binarize": "Split long right sides into chains of two variables.",
    "final": "Check the final rule shapes and preserve the source's empty-word membership.",
}
MAX_BODY = 65536


def grammar_data(grammar):
    text = dumps_lecture(grammar)
    rules = sorted(
        grammar.productions,
        key=lambda rule: (rule.lhs != grammar.start, rule.lhs, rule.rhs),
    )
    return {
        "text": text,
        "declarations": text.splitlines()[:3],
        "variables": sorted(grammar.variables),
        "terminals": sorted(grammar.terminals),
        "start": grammar.start,
        "rules": [
            {
                "lhs": rule.lhs,
                "rhs": list(rule.rhs),
                "text": (
                    format_rule(rule, grammar).replace(" -> ", " \u2192 ", 1)
                    if rule.rhs
                    else rule.lhs + " \u2192 \u03b5"
                ),
            }
            for rule in rules
        ],
    }


def convert(text):
    """Return the real eight snapshots and final checks as browser-friendly data."""
    original = loads_lecture(text)
    result = run_pipeline(original)
    report = result.cnf_report
    return {
        "complete": result.is_complete,
        "snapshots": [
            {
                "stage": step.stage,
                "explanation": step.explanation or EXPLANATIONS.get(step.stage, ""),
                "grammar": grammar_data(step.grammar),
            }
            for step in result.snapshots
        ],
        "checks": {
            "valid": report is not None and report.is_valid,
            "sourceHasEpsilon": derives_epsilon(original),
            "epsilonPreserved": derives_epsilon(original)
            == derives_epsilon(result.snapshots[-1].grammar),
            "issues": (
                [issue.message for issue in report.issues]
                if report
                else ["Missing conversion steps."]
            ),
        },
    }


class BrowserHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Keep the launch window readable instead of logging each asset request.
        pass

    def send_body(self, status, body, content_type="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        self.send_body(status, json.dumps(data, ensure_ascii=True).encode("utf-8"))

    def local_request(self):
        port = self.server.server_port
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") not in hosts or (
            origin is not None and origin not in {"http://" + host for host in hosts}
        ):
            self.send_json(
                403, {"error": {"message": "Use the local address shown in the launch window."}}
            )
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        path = urlsplit(self.path).path
        if path == "/favicon.ico":
            self.send_body(204, b"")
            return
        if path not in ASSETS:
            self.send_json(404, {"error": {"message": "Page not found."}})
            return
        filename, content_type = ASSETS[path]
        try:
            body = (WEB_ROOT / filename).read_bytes()
        except OSError:
            self.send_json(
                500,
                {
                    "error": {
                        "message": "Browser files are missing. Restore the web folder."
                    }
                },
            )
            return
        self.send_body(200, body, content_type)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0:
            self.send_json(
                400, {"error": {"message": "Send a JSON object with a text field."}}
            )
            return
        # Consume a bounded body before rejecting headers, so Windows clients
        # receive the error response rather than a reset from unread request data.
        self.connection.settimeout(5)
        try:
            body = self.rfile.read(min(length, MAX_BODY + 1))
        except (TimeoutError, ConnectionError):
            self.send_json(408, {"error": {"message": "Request timed out. Try again."}})
            return
        if length > MAX_BODY:
            self.send_json(
                413, {"error": {"message": "Enter a grammar smaller than 64 KB."}}
            )
            return
        if not self.local_request():
            return
        if self.path != "/api/convert":
            self.send_json(404, {"error": {"message": "Page not found."}})
            return
        if (
            self.headers.get("Content-Type", "").split(";")[0].strip()
            != "application/json"
        ):
            self.send_json(415, {"error": {"message": "Send grammar text as JSON."}})
            return
        try:
            payload = json.loads(body)
            if not isinstance(payload, dict) or not isinstance(
                payload.get("text"), str
            ):
                raise ValueError("A text field is required.")
        except (ValueError, UnicodeError):
            self.send_json(
                400, {"error": {"message": "Send a JSON object with a text field."}}
            )
            return
        try:
            response = convert(payload["text"])
        except GrammarError as error:
            problem = explain_input_error(error)
            self.send_json(
                422,
                {
                    "error": {
                        "message": problem.message,
                        "hint": problem.hint,
                        "line": problem.line,
                    }
                },
            )
            return
        except (ValueError, TypeError):
            self.send_json(
                500,
                {
                    "error": {
                        "message": "Conversion failed. Check the grammar and try again."
                    }
                },
            )
            return
        self.send_json(200, response)


def make_server(port=8765):
    return ThreadingHTTPServer(("127.0.0.1", port), BrowserHandler)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Open the local CFG browser view.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    try:
        server = make_server(args.port)
    except OSError as error:
        print(
            "Could not start browser view: {}. Try --port 8766.".format(error),
            file=sys.stderr,
        )
        return 2
    with server:
        address = "http://127.0.0.1:{}/".format(server.server_port)
        print(address, flush=True)
        print("Close this window or press Ctrl+C to stop.", flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
