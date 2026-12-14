"""Tiny stand-in for the platform: records each request as one JSON line, answers 200 {"ok":true}.
A key of `lpk_bad` gets 401. The demo `faildemo` is FAILED: its status carries lastFailure. Sends CORS headers so web/lilypad.html can be pointed at it.
Usage: mock_server.py <port-file> <log-file>"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer


class H(BaseHTTPRequestHandler):
    def cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST")
        self.send_header("Access-Control-Allow-Headers", "content-type, x-lilypad-key")

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.end_headers()

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n).decode()
        key = self.headers.get("X-Lilypad-Key", "")
        with open(sys.argv[2], "a") as f:
            f.write(json.dumps({"key": key, "body": json.loads(body)}) + "\n")
        code = 401 if key == "lpk_bad" else 200
        reply = {"ok": code == 200}
        req = json.loads(body)
        if code == 200 and req.get("name") == "faildemo" and req.get("action") == "status":
            cause = "Deployment failed | container: Task failed ELB health checks; app: exit code 1"
            reply.update(message="faildemo: FAILED\nLast failure: " + cause,
                         data={"name": "faildemo", "status": "FAILED", "lastFailure": cause})
        elif code == 200 and req.get("name") == "busydemo" and req.get("action") == "metrics":
            reply.update(message="*busydemo*: requests\n1h: 12  24h: 340  7d: 2,104  Total: 5,412 (since 2026-10-01)",
                         data={"name": "busydemo", "since": "2026-10-01T00:00:00Z", "asOf": "2026-10-28T12:00:00Z",
                               "requests": {"1h": 12, "24h": 340, "7d": 2104, "total": 5412},
                               "codes": {"2xx": 5180, "4xx": 201, "5xx": 31},
                               "latencyMs": {"p50": 42, "p95": 310}, "lastRequestAt": "2026-10-28T09:00:00Z"})
        elif code == 200 and req.get("action") == "history":
            events = [
                {"at": "2026-10-31T09:19:41Z", "type": "expired", "by": "schedule", "detail": ""},
                {"at": "2026-10-28T09:00:00Z", "type": "expiry-warned", "by": "schedule", "detail": "expires 2026-10-31T09:19:41Z"},
                {"at": "2026-10-01T09:19:41Z", "type": "live", "by": "jane@example.com", "detail": "3f9c2ab"},
                {"at": "2026-10-01T09:12:00Z", "type": "setup", "by": "jane@example.com", "detail": "org/repo @ main"},
            ]
            lines = ["%s  %s  by %s" % (e["at"], e["type"], e["by"]) for e in events]
            reply.update(message="*%s*: history (newest first)\n%s" % (req.get("name"), "\n".join(lines)),
                         data={"name": req.get("name"), "status": "UNDEPLOYED", "total": len(events), "events": events})
        elif code == 200 and req.get("action") == "shared":
            # busydemo has notes, with HTML and a javascript: link the web client must show as text; others have none.
            md = ("# Busy demo\n\nLogin: `demo` / `demo`\n\n- Step **one**\n  - Sub step\n- Step *two*\n\n1. First\n2. Second\n\n"
                  "| Page | Path |\n|---|---|\n| Home | `/` |\n\n```\ncurl -s /health\n```\n\n"
                  "> Seeded data resets on redeploy.\n\n<img src=x onerror=\"alert(1)\"> "
                  "[bad](javascript:alert(1)) [docs](https://example.com/docs)\n")
            if req.get("name") == "busydemo":
                reply.update(message=md, data={"name": "busydemo", "markdown": md, "sha": "4be0c2a91f3d",
                                               "commit": "3f9c2ab", "capturedAt": "2026-10-28T09:00:00Z"})
            else:
                text = "No SHARED.md for %s. Add a SHARED.md at the root of the repo, then redeploy." % req.get("name")
                reply.update(message=text, data={"name": req.get("name"), "markdown": "", "sha": "", "commit": "",
                                                 "capturedAt": ""})
        elif code == 200 and req.get("action") == "list":
            # Demos across two clients and none, for the web dashboard's sort and grouping.
            row = lambda name, client, status, days: {
                "name": name, "client": client, "status": status, "owner": "you@example.com",
                "url": "https://" + name + ("-" + client if client else "") + ".demo.example.com",
                "expiresAt": "2026-12-%02dT00:00:00Z" % days, "monthlyCost": 9.12 if status == "RUNNING" else None,
                "hasShared": name == "busydemo"}
            reply.update(data=[row("busydemo", "acme", "RUNNING", 20), row("shop", "globex", "RUNNING", 3),
                               row("alpha", "acme", "BUILDING", 25), row("faildemo", "", "FAILED", 10),
                               row("zeta", "", "RUNNING", 28),
                               # Expired projects: offline, kept, with a Deploy again button.
                               dict(row("early-projects-review", "altus", "UNDEPLOYED", 1), expiresAt="",
                                    keptUntil="2027-03-14T00:00:00Z"),
                               dict(row("oldshop", "", "UNDEPLOYED", 1), expiresAt="", keptUntil="2027-03-14T00:00:00Z"),
                               dict(row("draft", "globex", "CONFIGURED", 1), expiresAt="")])
        elif code == 200 and req.get("name") == "faildemo" and req.get("action") == "redeploy":
            reply.update(message="Redeploy started for faildemo (from FAILED: builds and creates it again).")
        out = json.dumps(reply).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.cors()
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


s = HTTPServer(("127.0.0.1", 0), H)
open(sys.argv[1], "w").write(str(s.server_port))
s.serve_forever()
