#!/usr/bin/env python3
"""Minimal web server for Day Log System — stdlib only."""
import json
import re
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LOGS_DIR = Path("day_logs")
WEB_DIR = Path("web")
LOGS_DIR.mkdir(exist_ok=True)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PRIORITIES = {"low", "medium", "high"}


# ---------- Storage helpers (shared format with CLI) ----------
def log_path(day: str) -> Path:
    return LOGS_DIR / f"log_{day}.json"


def load_log(day: str) -> dict:
    path = log_path(day)
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {"date": day, "entries": [], "notes": [], "plans": [], "habits": {}, "mood": None}


def save_log(day: str, data: dict) -> None:
    data["date"] = day
    data["updated_at"] = datetime.now().isoformat()
    path = log_path(day)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.replace(path)


def normalize_entry(item) -> dict:
    if isinstance(item, str):
        return {"text": item, "tags": [], "priority": "medium",
                "time_spent": 0, "timestamp": datetime.now().isoformat()}
    return {
        "text": item.get("text", ""),
        "tags": item.get("tags", []),
        "priority": item.get("priority", "medium"),
        "time_spent": item.get("time_spent", 0),
        "timestamp": item.get("timestamp", datetime.now().isoformat()),
    }


def normalize_plan(item) -> dict:
    if isinstance(item, str):
        return {"text": item, "tags": [], "priority": "medium",
                "timestamp": datetime.now().isoformat()}
    return {
        "text": item.get("text", ""),
        "tags": item.get("tags", []),
        "priority": item.get("priority", "medium"),
        "timestamp": item.get("timestamp", datetime.now().isoformat()),
    }


def normalize_log(data: dict) -> dict:
    return {
        "date": data.get("date", ""),
        "entries": [normalize_entry(e) for e in data.get("entries", [])],
        "notes": list(data.get("notes", [])),
        "plans": [normalize_plan(p) for p in data.get("plans", [])],
        "habits": dict(data.get("habits", {})),
        "mood": data.get("mood"),
    }


# ---------- HTTP handler ----------
class Handler(BaseHTTPRequestHandler):
    server_version = "DayLogWeb/1.0"

    # -- utilities --
    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str):
        if not path.exists():
            self._send_json(404, {"error": "not found"})
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError:
            return None

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    # -- routing --
    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            return self._send_file(WEB_DIR / "index.html", "text/html; charset=utf-8")
        if self.path == "/style.css":
            return self._send_file(WEB_DIR / "style.css", "text/css; charset=utf-8")
        if self.path == "/app.js":
            return self._send_file(WEB_DIR / "app.js", "application/javascript; charset=utf-8")

        if self.path == "/api/stats/weekly":
            return self._weekly_stats()

        m = re.match(r"^/api/log/(\d{4}-\d{2}-\d{2})$", self.path)
        if m:
            day = m.group(1)
            return self._send_json(200, normalize_log(load_log(day)))

        self._send_json(404, {"error": "not found"})

    def do_POST(self):
        body = self._read_json()
        if body is None:
            return self._send_json(400, {"error": "invalid JSON"})

        # /api/log/<day>/<action>
        m = re.match(r"^/api/log/(\d{4}-\d{2}-\d{2})/([a-z-]+)$", self.path)
        if not m:
            return self._send_json(404, {"error": "not found"})
        day, action = m.group(1), m.group(2)
        data = normalize_log(load_log(day))

        if action == "entry":
            text = (body.get("text") or "").strip()
            if not text:
                return self._send_json(400, {"error": "empty text"})
            tags = body.get("tags", [])
            if isinstance(tags, str):
                tags = [t.strip().lower() for t in tags.replace(",", " ").split() if t.strip()]
            priority = body.get("priority", "medium")
            if priority not in PRIORITIES:
                priority = "medium"
            time_spent = int(body.get("time_spent", 0) or 0)
            data["entries"].append({
                "text": text,
                "tags": tags,
                "priority": priority,
                "time_spent": time_spent,
                "timestamp": datetime.now().isoformat(),
            })
        elif action == "note":
            text = (body.get("text") or "").strip()
            if not text:
                return self._send_json(400, {"error": "empty text"})
            data["notes"].append(text)
        elif action == "plan":
            text = (body.get("text") or "").strip()
            if not text:
                return self._send_json(400, {"error": "empty text"})
            tags = body.get("tags", [])
            if isinstance(tags, str):
                tags = [t.strip().lower() for t in tags.replace(",", " ").split() if t.strip()]
            data["plans"].append({
                "text": text,
                "tags": tags,
                "priority": body.get("priority", "medium"),
                "timestamp": datetime.now().isoformat(),
            })
        elif action == "mood":
            data["mood"] = body.get("mood")
        elif action == "habit":
            name = (body.get("name") or "").strip().lower()
            if not name:
                return self._send_json(400, {"error": "empty name"})
            data["habits"][name] = not data["habits"].get(name, False)
        elif action.startswith("complete-plan-"):
            idx = int(action.rsplit("-", 1)[-1])
            if not (1 <= idx <= len(data["plans"])):
                return self._send_json(400, {"error": "bad index"})
            plan = data["plans"].pop(idx - 1)
            data["entries"].append({
                "text": plan["text"] + " ✅",
                "tags": plan.get("tags", []),
                "priority": plan.get("priority", "medium"),
                "time_spent": 0,
                "timestamp": datetime.now().isoformat(),
            })
        else:
            return self._send_json(404, {"error": "unknown action"})

        save_log(day, data)
        self._send_json(200, normalize_log(data))

    def do_DELETE(self):
        # /api/log/<day>/<kind>/<index>
        m = re.match(r"^/api/log/(\d{4}-\d{2}-\d{2})/(entries|notes|plans)/(\d+)$", self.path)
        if not m:
            return self._send_json(404, {"error": "not found"})
        day, kind, idx = m.group(1), m.group(2), int(m.group(3))
        data = normalize_log(load_log(day))
        if not (1 <= idx <= len(data[kind])):
            return self._send_json(400, {"error": "bad index"})
        data[kind].pop(idx - 1)
        save_log(day, data)
        self._send_json(200, data)

    # -- aggregation --
    def _weekly_stats(self):
        days, total_entries, total_minutes = [], 0, 0
        for i in range(7):
            day = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            data = normalize_log(load_log(day))
            e_count = len(data["entries"])
            minutes = sum(e["time_spent"] for e in data["entries"])
            days.append({"date": day, "entries": e_count, "minutes": minutes})
            total_entries += e_count
            total_minutes += minutes
        self._send_json(200, {
            "days": days,
            "total_entries": total_entries,
            "total_minutes": total_minutes,
        })


def main(host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"🚀 Day Log Web running at http://{host}:{port}")
    print("   Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped.")
        server.shutdown()


if __name__ == "__main__":
    main()
