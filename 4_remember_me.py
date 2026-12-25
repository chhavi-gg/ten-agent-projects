"""An agent that remembers you next time:  python 4_remember_me.py "I'm allergic to peanuts", then ask "Can I eat a satay?" """
import json
import sys
from datetime import date
from pathlib import Path

from kit import Tool, call, run, work

FILE, MOST = Path("memory.json"), 50
RULES = """You are a helpful friend. This is what you remember about the person:
{memory}
Save facts that will still matter next month, such as food, family or plans. Never save passwords, card numbers or other people's secrets.
If a fact has changed, forget the old one first. Use what you remember when you answer."""


def load():
    return json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}


def store(memory):
    FILE.write_text(json.dumps(memory, ensure_ascii=False, indent=2), encoding="utf-8")


def remember(topic, fact):
    memory = load()
    if topic not in memory and len(memory) >= MOST:
        raise ValueError("The memory is full. Forget something first.")
    memory[topic] = {"fact": fact[:200], "saved": date.today().isoformat()}
    store(memory)
    return "Saved"


def forget(topic):
    memory = load()
    if memory.pop(topic, None) is None:
        raise ValueError(f"No such topic. There is: {', '.join(memory) or 'nothing'}")
    store(memory)
    return "Forgotten"


def practice(message):
    def play(results):
        """Plays the model with three simple rules."""
        memory, words = load(), message.lower()
        if results:
            return "Got it. I'll keep that in mind."
        if words.startswith("forget") and memory:
            return call("forget", topic=next((topic for topic in memory if topic in words), next(iter(memory))))
        if words.startswith(("i ", "i'm", "my ")):
            return call("remember", topic="allergy" if "allerg" in words else words.split()[-1].strip(".!"), fact=message)
        known = "; ".join(entry["fact"] for entry in memory.values())
        return f"I remember this: {known}. So check that first." if known else "I don't know anything about you yet."
    return play


def reply(message, show=lambda line: None):
    memory = "\n".join(f"- {topic}: {entry['fact']} (saved {entry['saved']})" for topic, entry in load().items()) or "Nothing yet."
    tools = [Tool(remember, "Saves one fact under a one-word topic.", topic=str, fact=str), Tool(forget, "Deletes a topic.", topic=str)]
    return work(message, tools, RULES.format(memory=memory), practice(message), show=show)


def main():
    if len(sys.argv) > 1:
        print(reply(sys.argv[1], print))
    else:
        for message in ["I'm allergic to peanuts", "Can I eat a satay?"]:
            print(f"You: {message}\n{reply(message, print)}\n")
    print(f"\nEverything it knows is in {FILE}. Open it, change it, or delete it.")


if __name__ == "__main__":
    run(main)
