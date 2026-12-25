"""An agent that finds things in your files:  python 2_file_finder.py "Who repaired the projector?" my-folder"""
import re
import sys
from pathlib import Path

from kit import Tool, call, run, short, work

RULES = "Answer from the files only. Search first, then read. Name the file you used. If you can't find it, say so."
KINDS = {".txt", ".md", ".csv", ".json", ".py", ".html"}


def tools_for(folder):
    folder = Path(folder).resolve()

    def files():
        return [path for path in sorted(folder.rglob("*")) if path.is_file() and path.suffix in KINDS and not any(part.startswith(".") for part in path.relative_to(folder).parts)]

    def search(word):
        found = []
        for path in files():
            for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if word.lower() in line.lower():
                    found.append(f"{path.relative_to(folder).as_posix()}:{number}: {short(line, 160)}")
        return found[:20] or "Nothing found. Try another word."

    def read(file):
        path = (folder / file).resolve()
        if path not in files():  # Stops ../ tricks, hidden files and anything outside the folder.
            raise ValueError("No such file here")
        return path.read_text(encoding="utf-8", errors="replace")[:6000]

    return [Tool(search, "Finds a word in the files. Returns file:line: text.", word=str), Tool(read, "Reads one file.", file=str)]


def practice(question):
    words = sorted(re.findall(r"\w{4,}", question.lower()), key=len, reverse=True) or ["office"]

    def play(results):
        """Plays the model: search the longest word, read the first match, pick the line with most words in common."""
        if not results or isinstance(results[-1], str) and results[-1].startswith("Nothing") and len(results) < len(words):
            return call("search", word=words[len(results)])
        if isinstance(results[-1], list):
            return call("read", file=results[-1][0].split(":")[0])
        lines = [line for line in results[-1].splitlines() if line.strip()]
        best = max(lines, key=lambda line: (sum(word[:6] in line.lower() for word in words), len(line)))
        source = next((result[0].split(":")[0] for result in results if isinstance(result, list)), None)
        return f"{best} (from {source})" if source else "I couldn't find that in the files."
    return play


def main():
    question = sys.argv[1] if len(sys.argv) > 1 else "Who repaired the projector?"
    folder = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent / "data" / "office"
    if not folder.is_dir():
        sys.exit(f"Can't find the folder {folder}")
    print(question)
    print("\n" + work(question, tools_for(folder), RULES, practice(question), show=print))


if __name__ == "__main__":
    run(main)
