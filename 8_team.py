"""Three agents, three jobs:  python 8_team.py "how honeybees share directions" """
import sys
from pathlib import Path

from kit import Tool, call, run, work

FACTS, ROUNDS = Path(__file__).parent / "data" / "facts.md", 3
GOOD = "How do bees share directions? They dance. In the waggle dance, the angle shows which way to fly and the length shows how far. Karl von Frisch explained it, and shared a Nobel Prize in 1973."


def read_facts():
    return FACTS.read_text(encoding="utf-8")


def researcher(topic, show):
    """The only one who can look things up."""
    tools = [Tool(read_facts, "Reads the fact sheet.")]
    return work(f"Topic: {topic}", tools, "You are a researcher. Reply with a list of facts from the fact sheet that fit the topic. Add nothing of your own. If none fit, reply with only: NONE",
                lambda results: results[0].strip() if results else call("read_facts"), show=show)


def writer(topic, facts, notes, show):
    """Sees the facts and the notes, and nothing else."""
    draft = GOOD if notes else GOOD.replace("1973", "1975")  # Practice: the first draft has a mistake, so you can watch it get caught.
    return work(f"Topic: {topic}\nFacts:\n{facts}\nNotes on your last draft: {notes or 'none'}", [], "You are a writer. Write at most 60 simple words, using only these facts. Reply with the text only.", lambda results: draft, show=show)


def checker(facts, draft, show):
    """Never told who wrote it, so it has no reason to be kind."""
    verdict = "PASS" if "1973" in draft else "The year is wrong. The facts say 1973."
    return work(f"Facts:\n{facts}\n\nText:\n{draft}", [], "You are a checker. Compare every name, number and claim with the facts. Reply with only PASS, or with a short list of what to fix.", lambda results: verdict, show=show).strip()


def team(topic, show=lambda line: None):
    facts, notes, draft = researcher(topic, show), "", ""
    show(f"Researcher found {len(facts.splitlines())} facts")
    if facts.strip() == "NONE":
        return "The fact sheet has nothing on this topic.", False
    for turn in range(1, ROUNDS + 1):
        draft = writer(topic, facts, notes, show)
        notes = checker(facts, draft, show)
        show(f"Draft {turn}: {draft}\nChecker: {notes}\n")
        if notes == "PASS":
            return draft, True
    return draft, False


def main():
    text, passed = team(sys.argv[1] if len(sys.argv) > 1 else "how honeybees share directions", print)
    print(("Ready:\n" if passed else "Not checked, so read it carefully:\n") + text)


if __name__ == "__main__":
    run(main)
