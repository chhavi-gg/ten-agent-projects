"""A tool server: any AI app that speaks MCP can use these tools. Project 9 starts it for you.

It reads one JSON message per line and answers with one line. That's the whole idea of MCP over stdio."""
import json
import sys

VERSION, OLDER = "2026-07-28", ["2025-11-25", "2025-06-18"]
SHELF = {"Quest": 3, "Vision": 0, "Pico": 1}
NAME = {"name": "headset-shelf", "version": "1.0.0"}


def headsets_left(model):
    if model not in SHELF:
        raise ValueError(f"No such model. There is: {', '.join(SHELF)}")
    return f"{SHELF[model]} left"


def borrow(model):
    if headsets_left(model) == "0 left":
        raise ValueError(f"No {model} left")
    SHELF[model] -= 1
    return f"One {model} is yours for 7 days. {headsets_left(model)}."


FUNCTIONS = {"headsets_left": headsets_left, "borrow": borrow}
INPUTS = {"type": "object", "properties": {"model": {"type": "string", "enum": list(SHELF)}}, "required": ["model"]}
TOOLS = [{"name": "borrow", "description": "Borrows one headset.", "inputSchema": INPUTS, "annotations": {"readOnlyHint": False}},
         {"name": "headsets_left", "description": "How many of a model are on the shelf.", "inputSchema": INPUTS, "annotations": {"readOnlyHint": True}}]


class Refused(Exception):
    def __init__(self, code, message, **data):
        self.error = {"code": code, "message": message, **({"data": data} if data else {})}


def answer(method, params):
    if method == "initialize":  # How apps from before July 2026 say hello.
        wanted = params.get("protocolVersion")
        return {"protocolVersion": wanted if wanted in OLDER else OLDER[0], "capabilities": {"tools": {}}, "serverInfo": NAME}
    version = params.get("_meta", {}).get("io.modelcontextprotocol/protocolVersion", VERSION)
    if version not in [VERSION, *OLDER]:
        raise Refused(-32022, "Unsupported protocol version", supported=[VERSION], requested=version)
    if method == "server/discover":
        return {"supportedVersions": [VERSION], "capabilities": {"tools": {}}, "ttlMs": 0, "cacheScope": "private"}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS, "ttlMs": 60_000, "cacheScope": "public"}
    if method == "tools/call":
        if params.get("name") not in FUNCTIONS:
            raise Refused(-32602, "Unknown tool")
        try:
            text, wrong = FUNCTIONS[params["name"]](**params.get("arguments", {})), False
        except (ValueError, TypeError) as problem:  # The agent reads this and can try something else.
            text, wrong = str(problem), True
        return {"content": [{"type": "text", "text": text}], "isError": wrong}
    raise Refused(-32601, "Method not found")


def main():
    for line in sys.stdin.buffer:
        message = {}
        try:
            message = json.loads(line)
            if "id" not in message:
                continue  # A notification. It wants no answer.
            result = answer(message["method"], message.get("params") or {})
            reply = {"result": {"resultType": "complete", **result, "_meta": {"io.modelcontextprotocol/serverInfo": NAME}}}
        except Refused as problem:
            reply = {"error": problem.error}
        except (ValueError, KeyError, TypeError, AttributeError):
            reply = {"error": {"code": -32600, "message": "Not a valid request"}}
        found = message.get("id") if isinstance(message, dict) else None
        sys.stdout.buffer.write(json.dumps({"jsonrpc": "2.0", "id": found, **reply}).encode() + b"\n")  # Nothing else may be printed here.
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
