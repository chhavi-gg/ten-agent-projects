"""An agent that keeps its own to-do list:  python 5_picnic_planner.py "A picnic for 6 people, under 1500 rupees" """
import json
import sys
from pathlib import Path

from kit import Limits, Tool, call, run, work

PRICES = json.loads((Path(__file__).parent / "data" / "prices.json").read_text(encoding="utf-8"))
RULES = """First write your to-do list with plan. Then do one task at a time and tick it with done.
Prices must come from price, and totals from add_up. Finish only when every task is ticked. End with the shopping list and its total."""


class List:
    """The list lives in code, so the agent can't lose it or pretend it is finished."""
    def __init__(self):
        self.tasks = {}

    def plan(self, tasks):
        self.tasks = {task.strip(): False for task in tasks.split(";") if task.strip()}
        return self.show()

    def done(self, task):
        if task not in self.tasks:
            raise ValueError(f"Not on the list. Open: {self.open()}")
        self.tasks[task] = True
        return self.show()

    def open(self):
        return [task for task, ticked in self.tasks.items() if not ticked]

    def show(self):
        return " | ".join(f"[{'x' if ticked else ' '}] {task}" for task, ticked in self.tasks.items())


def price(item):
    if item not in PRICES:
        raise ValueError(f"Not in the shop. There is: {', '.join(PRICES)}")
    return PRICES[item]


def add_up(items, budget):
    """Takes 'bread x2; juice x1'. Models are weak at sums, so code does them."""
    total = 0
    for item in items.split(";"):
        name, _, count = item.strip().partition(" x")
        total += price(name) * int(count or 1)
    return {"total": total, "left": budget - total, "fits": total <= budget}


BASKET = "bread x3; cheese x2; apples x2; juice x2; cups x1"
SCRIPT = [("plan", {"tasks": "Check prices; Fill the basket; Check the budget"}), ("price", {"item": "bread"}), ("price", {"item": "cheese"}), ("done", {"task": "Check prices"}),
          ("done", {"task": "Fill the basket"}), ("add_up", {"items": BASKET, "budget": 1500}), ("done", {"task": "Check the budget"})]


def practice(results):
    """Plays the model by following a script. The results are real."""
    if len(results) < len(SCRIPT):
        name, values = SCRIPT[len(results)]
        return call(name, **values)
    return f"Shopping list: {BASKET}. Total ₹{results[5]['total']}, with ₹{results[5]['left']} left."


def agent(goal, show=lambda line: None):
    todo = List()
    tools = [Tool(todo.plan, "Writes the to-do list. Separate tasks with ;", tasks=str), Tool(todo.done, "Ticks one task. Use its exact words.", task=str),
             Tool(price, "The price of one item in rupees.", item=str), Tool(add_up, "Adds up a basket such as 'bread x2; juice x1'.", items=str, budget=int)]
    answer = work(goal, tools, RULES, practice, show=show, limits=Limits(turns=20))
    if todo.open():  # Don't trust "all done". Look at the list.
        answer += f"\nNot finished: {', '.join(todo.open())}"
    return answer


def main():
    goal = sys.argv[1] if len(sys.argv) > 1 else "A picnic for 6 people, under 1500 rupees"
    print(goal)
    print("\n" + agent(goal, print))


if __name__ == "__main__":
    run(main)
