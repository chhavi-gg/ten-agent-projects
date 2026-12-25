"""The smallest agent, with its loop in plain sight:  python 1_guess_number.py 73"""
import random
import sys

from kit import ask, call, run, text_of, Tool

RULES = "Find the secret whole number from 1 to 100 with as few guesses as you can. Use the guess tool. When it says correct, tell the person the number and how many guesses you took."


def practice(seen):
    """Plays the model: always guess the middle of what is left."""
    low, high = 1, 100
    for number, answer in seen:
        if answer == "correct":
            return f"It's {number}. I needed {len(seen)} guesses."
        low, high = (number + 1, high) if answer == "higher" else (low, number - 1)
    return call("guess", number=(low + high) // 2)


def play(secret, show=print):
    def guess(number):
        return "correct" if number == secret else "higher" if number < secret else "lower"

    tool = Tool(guess, "Guess a number. Answers higher, lower or correct.", number=int)
    history, seen = [{"type": "user_input", "content": "Find my number."}], []
    for _ in range(12):  # An agent always needs a limit.
        steps, _ = ask(history, practice(seen), [tool], RULES)           # 1. Think: the model picks the next step.
        history += steps
        requests = [step for step in steps if step["type"] == "function_call"]
        if not requests:
            return text_of(steps)                                        # 4. Done: it answered instead of acting.
        for request in requests:
            answer = tool.use(request["arguments"], None)                # 2. Act: your code runs the tool.
            seen.append((request["arguments"].get("number"), answer))
            show(f"  {request['arguments'].get('number')}? {answer}")
            history.append({"type": "function_result", "name": "guess", "call_id": request["id"],
                            "result": [{"type": "text", "text": answer}]})  # 3. Look: the model sees what happened.
    return "I couldn't find it in 12 turns."


def main():
    secret = int(sys.argv[1]) if len(sys.argv) > 1 else random.randint(1, 100)
    if not 1 <= secret <= 100:
        sys.exit("Pick a number from 1 to 100")
    print(play(secret))


if __name__ == "__main__":
    run(main)
