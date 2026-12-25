"""Checks every project without a key:  python -m unittest"""
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).parent
os.environ.pop("GEMINI_API_KEY", None)
sys.path.insert(0, str(HERE))
with redirect_stderr(io.StringIO()):
    import kit
load = importlib.import_module


class StandIn(BaseHTTPRequestHandler):
    """Plays Gemini: asks for a tool once, then answers with what the tool said."""
    seen = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.seen.append(body)
        last = body["input"][-1]
        steps = [{"type": "thought", "signature": "abc"}]
        steps += kit.say(f"It said {last['result'][0]['text']}") if last["type"] == "function_result" else kit.call("double", number=4) + kit.call("missing")
        data = json.dumps({"steps": steps, "usage": {"total_tokens": 30}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class Projects(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)

    def serve(self, handler):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}"

    def test_every_project_runs(self):
        expected = {"1_guess_number.py": "It's ", "2_file_finder.py": "Lakshmi", "3_web_reader.py": "I ignored them", "4_remember_me.py": "peanuts. So check", "5_picnic_planner.py": "₹110 left",
                    "6_email_drafts.py": "drafted 2 of 2", "7_ask_database.py": "borrowed 3 times", "8_team.py": "Ready:", "9_tool_server.py": "One Pico is yours"}
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        runs = {name: subprocess.Popen([sys.executable, str(HERE / name)], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for name in expected}
        for name, words in expected.items():
            out, err = runs[name].communicate(b"y\ny\n" if name[0] in "69" else b"")
            with self.subTest(name):
                self.assertEqual(runs[name].returncode, 0, err.decode())
                self.assertIn(words, out.decode("utf-8"))

    def test_loop_with_real_requests(self):
        def double(number):
            return number * 2
        limits = kit.Limits()
        with patch.object(kit, "KEY", "test"), patch.object(kit, "BASE", self.serve(StandIn)):
            answer = kit.work("Go", [kit.Tool(double, "Doubles.", number=int)], "Be kind", None, limits=limits)
        self.assertEqual(answer, "It said Error: there is no such tool")
        first, second = StandIn.seen
        self.assertEqual((first["system_instruction"], first["store"], first["tools"][0]["parameters"]["required"]), ("Be kind", False, ["number"]))
        self.assertEqual([step["type"] for step in second["input"]], ["user_input", "thought", "function_call", "function_call", "function_result", "function_result"])
        self.assertEqual((second["input"][4]["result"][0]["text"], limits.spent), ("8", 60))

    def test_limits(self):
        again = lambda results: kit.call("wait")
        tool = kit.Tool(lambda: "ok", "Waits.", name="wait")
        for limits, words in [(kit.Limits(turns=3), "3 turns"), (kit.Limits(tokens=1), "1 tokens"), (kit.Limits(seconds=0), "0 seconds")]:
            self.assertIn(words, kit.work("Go", [tool], "", again, limits=limits))
        stopped = kit.Limits()
        self.assertIn("pressed stop", kit.work("Go", [tool], "", again, limits=stopped, show=lambda line: setattr(stopped, "stopped", True)))

    def test_1_finds_every_number(self):
        game = load("1_guess_number")
        for secret in (1, 37, 100):
            self.assertIn(f"It's {secret}.", game.play(secret, lambda line: None))

    def test_2_stays_in_the_folder(self):
        Path("box").mkdir()
        Path("secret.txt").write_text("private")
        Path("box/.env.txt").write_text("private")
        search, read = load("2_file_finder").tools_for("box")
        self.assertIn("Nothing", search.use({"word": "private"}, None))
        self.assertEqual(read.name, "read")
        for name in ["../secret.txt", ".env.txt", str(Path("secret.txt").resolve())]:
            self.assertIn("No such file", read.use({"file": name}, None))

    def test_3_public_pages_only(self):
        web = load("3_web_reader")
        for url in ["http://127.0.0.1/", "http://localhost/", "http://169.254.169.254/x", "http://192.168.1.1/", "http://[::1]/", "file:///etc/passwd", "nonsense"]:
            with self.subTest(url), self.assertRaises(ValueError):
                web.check(url)
        page = web.read_page(web.SAMPLE)["text"]
        self.assertNotIn("console.log", page)
        self.assertNotIn("color", page)

    def test_4_memory(self):
        friend = load("4_remember_me")
        friend.reply("I'm allergic to peanuts")
        self.assertIn("allergy", friend.load())
        friend.reply("forget my allergy")
        self.assertEqual(friend.load(), {})

    def test_5_list_cannot_be_skipped(self):
        planner = load("5_picnic_planner")
        with patch.object(planner, "SCRIPT", planner.SCRIPT[:-1]):
            self.assertIn("Not finished: Check the budget", planner.agent("Go"))
        self.assertFalse(planner.add_up("juice x9", 1500)["fits"])

    def test_6_no_means_no(self):
        desk = load("6_email_drafts")
        self.assertIn("0 of 2", kit.work(desk.GOAL, desk.TOOLS, desk.RULES, desk.practice, limits=kit.Limits(turns=20)))
        self.assertFalse(Path("drafts").exists())

    def test_7_database_is_read_only(self):
        book = load("7_ask_database")
        book.make_sample(Path("library.db"))
        database = book.open_to_read("library.db")
        self.addCleanup(database.close)
        query = book.tools_for(database)[1]
        for sql in ["DELETE FROM loans", "DROP TABLE books", "ATTACH 'x.db' AS x", "PRAGMA writable_schema = 1", "SELECT 1; SELECT 2"]:
            with self.subTest(sql):
                self.assertTrue(str(query.use({"sql": sql}, None)).startswith("Error"))
        with patch.object(book, "SECONDS", 0.2):
            self.assertIn("interrupted", query.use({"sql": "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n) SELECT COUNT(*) FROM n"}, None))

    def test_8_checker_sends_it_back(self):
        lines = []
        text, passed = load("8_team").team("bees", lines.append)
        self.assertTrue(passed)
        self.assertIn("1973", text)
        self.assertTrue(any("year is wrong" in line for line in lines))

    def test_9_tool_server(self):
        project = load("9_tool_server")
        with project.Server([sys.executable, str(HERE / "headset_server.py")]) as server:
            borrow, left = server.tools()
            self.assertEqual((borrow.ask_first, left.ask_first), (True, False))
            self.assertEqual(left.use({"model": "Quest"}, None), "3 left")
            self.assertIn("Error: No Vision left", borrow.use({"model": "Vision"}, lambda *_: True))
            with self.assertRaises(RuntimeError):
                server.ask("tools/call", name="nothing")
            server.process.stdin.write(b"oops\n[]\n")  # Bad lines must not stop it.
            self.assertEqual(left.use({"model": "Pico"}, None), "1 left")
        self.assertEqual(server.process.returncode, 0)

    def test_10_control_room(self):
        room = load("10_control_room")
        room.Room.job, room.Room.pause = None, 0
        url = self.serve(room.Room)

        def send(path, body=None, headers={"X-Control-Room": "1"}):
            request = urllib.request.Request(url + path, None if body is None else json.dumps(body).encode(), headers)
            try:
                with urllib.request.urlopen(request) as reply:
                    return json.load(reply)
            except urllib.error.HTTPError as problem:
                with problem:
                    return problem.code

        def wait(ready):
            for _ in range(200):
                state = send("/state")
                if ready(state):
                    return state
                time.sleep(0.02)
            self.fail(f"Waited too long: {state}")
        self.assertEqual(send("/start", {}, {}), 403)
        self.assertEqual(send("/start", {}, {"X-Control-Room": "1", "Host": "evil.example"}), 403)
        send("/start", {})
        first = wait(lambda state: state["question"])["question"]
        send("/answer", {"id": first["id"] + 5, "yes": True})
        self.assertEqual(send("/state")["question"], first, "A wrong id must not count")
        send("/answer", {"id": first["id"], "yes": True})
        second = wait(lambda state: state["question"] and state["question"]["id"] != first["id"])
        send("/stop", {})
        end = wait(lambda state: not state["running"])
        self.assertIn("pressed stop", end["lines"][-1])
        self.assertEqual([path.name for path in Path("drafts").iterdir()], ["1.eml"])
        self.assertEqual(len(Path("agent.log").read_text(encoding="utf-8").splitlines()), len(end["lines"]))


if __name__ == "__main__":
    unittest.main()
