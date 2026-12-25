"""Everything the ten agents share: the model, and the loop. Without a key, it uses the practice replies in each project."""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("GEMINI_URL", "https://generativelanguage.googleapis.com/v1beta")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-helium")
KEY = os.environ.get("GEMINI_API_KEY")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # So ₹ and emoji also work when you save the output to a file on Windows.

if not KEY:
    print("Practice mode: these replies are examples. Set GEMINI_API_KEY to talk to the real model.\n", file=sys.stderr)


class GeminiError(Exception):
    pass


def post(path, body):
    request = urllib.request.Request(f"{BASE}/{path}", json.dumps(body).encode(), {
        "Content-Type": "application/json",
        "x-goog-api-key": KEY,  # In a header, so the key never ends up in a web address or a log.
        "Api-Revision": "2026-05-20",
    })
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            details = json.load(error)
            details = details[0] if isinstance(details, list) else details  # Some addresses wrap it in a list.
            reason = details["error"]["message"]
        except (ValueError, KeyError, IndexError, TypeError):
            reason = error.reason
        raise GeminiError(f"Gemini said no ({error.code}): {reason}") from None
    except OSError as error:
        raise GeminiError(f"Couldn't reach Gemini: {error}") from None


def say(text):
    """A practice reply, in the same shape as a real one."""
    return [{"type": "model_output", "content": [{"type": "text", "text": text}]}]


def call(name, /, **arguments):
    """A practice request to use a tool, in the same shape as a real one."""
    return [{"type": "function_call", "id": f"practice-{name}", "name": name, "arguments": arguments}]


def ask(history, practice, tools=(), rules=""):
    """Send everything so far. Returns the steps the model took, and the tokens you pay for."""
    if not KEY:
        steps = practice if isinstance(practice, list) else say(practice)
        return steps, len(json.dumps(history)) // 4  # A rough count, so budgets work in practice mode too.
    body = {"model": MODEL, "store": False, "input": history}
    if tools:
        body["tools"] = [{"type": "function", "name": tool.name, "description": tool.description, "parameters": tool.inputs} for tool in tools]
    if rules:
        body["system_instruction"] = rules
    reply = post("interactions", body)
    return reply["steps"], (reply.get("usage") or {}).get("total_tokens", 0)


def text_of(steps):
    return "".join(part["text"] for step in steps if step["type"] == "model_output"
                   for part in step["content"] if part["type"] == "text")


class Tool:
    """A function the agent may ask for. ask_first means a person must say yes each time."""
    def __init__(self, function, description, ask_first=False, name=None, inputs=None, **fields):
        self.function, self.description, self.ask_first = function, description, ask_first
        self.name = name or function.__name__
        kinds = {str: "string", int: "integer", float: "number", bool: "boolean"}
        self.inputs = inputs or {"type": "object", "properties": {field: {"type": kinds[kind]} for field, kind in fields.items()}, "required": list(fields)}

    def use(self, values, allow):
        """Always returns something the agent can read, even when it goes wrong."""
        missing = [field for field in self.inputs.get("required", []) if field not in values]
        if missing:
            return f"Error: missing {', '.join(missing)}"
        if self.ask_first and not allow(self.name, values):
            return "The person said no. Don't try this again."
        try:
            return self.function(**values)
        except Exception as problem:  # The agent reads the problem and can try another way.
            return f"Error: {problem}"


class Limits:
    """Stops an agent that runs too long, costs too much, or is told to stop."""
    def __init__(self, turns=10, seconds=120, tokens=100_000):
        self.turns, self.seconds, self.tokens = turns, seconds, tokens
        self.turn = self.spent = 0
        self.start, self.stopped = time.monotonic(), False

    def reason(self):
        if self.stopped:
            return "you pressed stop"
        if self.turn >= self.turns:
            return f"it took {self.turns} turns"
        if self.spent >= self.tokens:
            return f"it used {self.tokens:,} tokens"
        if time.monotonic() - self.start >= self.seconds:
            return f"it ran for {self.seconds} seconds"


def work(goal, tools, rules, practice, allow=lambda name, values: False, show=lambda line: None, limits=None):
    """The agent: think, act, look, repeat. practice plays the model when there is no key."""
    history, results, limits = [{"type": "user_input", "content": goal}], [], limits or Limits()
    by_name = {tool.name: tool for tool in tools}
    while not (reason := limits.reason()):
        steps, tokens = ask(history, None if KEY else practice(results), tools, rules)
        limits.turn, limits.spent = limits.turn + 1, limits.spent + tokens
        history += steps
        requests = [step for step in steps if step["type"] == "function_call"]
        if not requests:
            return text_of(steps)
        for request in requests:
            name, values = request["name"], request["arguments"]
            result = "Stopped" if limits.stopped else by_name[name].use(values, allow) if name in by_name else "Error: there is no such tool"
            text = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
            results.append(result)
            show(f"  {name}({', '.join(short(value) for value in values.values())}) -> {short(text)}")
            history.append({"type": "function_result", "name": name, "call_id": request["id"], "result": [{"type": "text", "text": text}]})
    return f"I stopped because {reason}."


def short(value, size=70):
    text = " ".join(str(value).split())
    return text if len(text) <= size else text[:size - 1] + "…"


def yes_or_no(name, values):
    """Asks the person at the keyboard."""
    print(f"\n  The agent wants to use {name}:")
    for field, value in values.items():
        print(f"    {field}: {value}")
    try:
        return input("  Allow it? (y/n) ").strip().lower() == "y"
    except EOFError:
        return False


def run(main):
    """Start a project and turn problems into one clear line."""
    try:
        main()
    except GeminiError as problem:
        sys.exit(str(problem))
    except KeyboardInterrupt:
        print()
