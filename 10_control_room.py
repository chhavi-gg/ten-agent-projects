"""Watch an agent, say yes or no, and stop it, all on one page:  python 10_control_room.py, then open http://localhost:8000"""
import importlib
import json
import os
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from kit import GeminiError, Limits, run, work

desk = importlib.import_module("6_email_drafts")  # The same agent as project 6, with better controls.
PAGE = (Path(__file__).parent / "web" / "index.html").read_bytes()
LOG, WAIT = Path("agent.log"), 300


class Job:
    """One run of the agent: its limits, its log, and the question it is waiting on."""
    def __init__(self, pause=0.0):
        self.limits, self.pause = Limits(turns=20, seconds=600, tokens=50_000), pause
        self.lines, self.question, self.answer, self.running = [], None, None, True
        self.answered = threading.Event()

    def note(self, line):
        """On the page, and in a file that is still there after a crash."""
        self.lines.append(line.strip())
        with LOG.open("a", encoding="utf-8") as file:
            file.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "line": line.strip()}, ensure_ascii=False) + "\n")
        time.sleep(self.pause)

    def allow(self, name, values):
        number = len(self.lines)
        self.answer = None
        self.answered.clear()
        self.question = {"id": number, "tool": name, "values": values}
        self.answered.wait(WAIT)  # No answer means no.
        self.question = None
        self.note(f"You said {'yes' if self.answer else 'no'} to {name}")
        return self.answer is True

    def reply(self, number, yes):
        """An answer counts only for the question on screen, so a late click can't approve the next one."""
        if self.question and self.question["id"] == number:
            self.answer = yes is True
            self.answered.set()

    def stop(self):
        self.limits.stopped = True
        self.answered.set()

    def run(self):
        try:
            self.note(work(desk.GOAL, desk.TOOLS, desk.RULES, desk.practice, self.allow, self.note, self.limits))
        except GeminiError as problem:
            self.note(str(problem))
        except Exception as problem:
            self.note(f"The agent broke: {type(problem).__name__}. The details are in the window where you started it.")
            raise
        finally:
            self.running = False

    def state(self):
        limits = self.limits
        return {"running": self.running, "lines": self.lines, "question": self.question, "turns": [limits.turn, limits.turns], "tokens": [limits.spent, limits.tokens]}


class Room(BaseHTTPRequestHandler):
    job, lock, pause = None, threading.Lock(), 0.6

    def do_GET(self):
        if self.path == "/":
            return self.reply(200, "text/html; charset=utf-8", PAGE)
        self.state() if self.path == "/state" and self.trusted() else self.reply(404, "text/plain", b"Not found")

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if not self.trusted() or size > 1000:
            return self.reply(403, "text/plain", b"Not allowed")
        try:
            body = json.loads(self.rfile.read(size) or b"{}")
        except ValueError:
            return self.reply(400, "text/plain", b"Not JSON")
        with self.lock:
            job = Room.job
            if self.path == "/start" and not (job and job.running):  # One agent at a time.
                Room.job = Job(self.pause)
                threading.Thread(target=Room.job.run, daemon=True).start()
            elif self.path == "/stop" and job:
                job.stop()
            elif self.path == "/answer" and job:
                job.reply(body.get("id"), body.get("yes"))
        self.state()

    def trusted(self):
        """Other websites open in your browser can't set this header, so they can't press yes for you."""
        return self.headers.get("X-Control-Room") == "1" and (self.headers.get("Host") or "").split(":")[0] in ("localhost", "127.0.0.1")

    def state(self):
        self.reply(200, "application/json", json.dumps(Room.job.state() if Room.job else {"running": False, "lines": [], "question": None}).encode())

    def reply(self, status, kind, data):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def main():
    port = int(os.environ.get("PORT", 8000))
    print(f"Open http://localhost:{port} (press Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), Room).serve_forever()  # Only this computer can open it.


if __name__ == "__main__":
    run(main)
