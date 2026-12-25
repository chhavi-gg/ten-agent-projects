"""An agent that uses tools from another program, through MCP:  python 9_tool_server.py "Borrow a Vision, or a Pico if there's none" """
import json
import subprocess
import sys
from pathlib import Path

from kit import Tool, call, run, work, yes_or_no

VERSION = "2026-07-28"
RULES = "Help people borrow a headset. Check the shelf before you borrow."


class Server:
    """Starts a tool server and talks to it, one line each way."""
    def __init__(self, command):
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.number = 0
        if VERSION not in self.ask("server/discover")["supportedVersions"]:
            raise RuntimeError(f"This server doesn't speak MCP {VERSION}")

    def ask(self, method, **params):
        self.number += 1
        params["_meta"] = {"io.modelcontextprotocol/protocolVersion": VERSION, "io.modelcontextprotocol/clientCapabilities": {},
                           "io.modelcontextprotocol/clientInfo": {"name": "small-agent", "version": "1.0.0"}}
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.number, "method": method, "params": params}).encode() + b"\n")
        self.process.stdin.flush()
        for line in self.process.stdout:
            reply = json.loads(line)
            if reply.get("id") == self.number:  # Skip any messages that aren't our answer.
                if "error" in reply:
                    raise RuntimeError(reply["error"]["message"])
                return reply["result"]
        raise RuntimeError("The server stopped")

    def tools(self):
        """The agent learns what the server can do by asking it."""
        return [self.wrap(tool) for tool in self.ask("tools/list")["tools"]]

    def wrap(self, tool):
        def use(**values):
            result = self.ask("tools/call", name=tool["name"], arguments=values)
            text = "\n".join(part["text"] for part in result["content"] if part["type"] == "text")
            return f"Error: {text}" if result.get("isError") else text
        # A server can say its tool only reads. Believe that only from servers you trust. Everything else needs a yes.
        safe = tool.get("annotations", {}).get("readOnlyHint") is True
        return Tool(use, tool.get("description", ""), ask_first=not safe, name=tool["name"], inputs=tool["inputSchema"])

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.process.stdin.close()
        try:
            self.process.wait(5)
        except subprocess.TimeoutExpired:
            self.process.kill()
        self.process.stdout.close()


def practice(results):
    """Plays the model by following a script. The server and your answer are real."""
    steps = [("headsets_left", "Vision"), ("headsets_left", "Pico"), ("borrow", "Pico")]
    if len(results) < len(steps):
        name, model = steps[len(results)]
        return call(name, model=model)
    return f"There's no Vision on the shelf. {results[2]}" if "yours" in results[2] else "There's no Vision, and I didn't borrow the Pico."


def main():
    goal = sys.argv[1] if len(sys.argv) > 1 else "Borrow a Vision, or a Pico if there's none"
    with Server([sys.executable, str(Path(__file__).parent / "headset_server.py")]) as server:
        tools = server.tools()
        print(f"The server offers: {', '.join(tool.name for tool in tools)}\n\n{goal}")
        print("\n" + work(goal, tools, RULES, practice, yes_or_no, print))


if __name__ == "__main__":
    run(main)
