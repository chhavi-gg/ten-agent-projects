"""An agent that answers from a database, and can only read it:  python 7_ask_database.py "Which book was borrowed most?" """
import sqlite3
import sys
import time
from pathlib import Path

from kit import Tool, call, run, work

RULES = "Answer from the database. Look at tables first, then write one SQLite query. If a query fails, read the error and fix it. Give the number that proves your answer."
MOST_ROWS, SECONDS = 50, 3


def make_sample(path):
    with sqlite3.connect(path) as database:
        database.executescript("""
            CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, shelf TEXT);
            CREATE TABLE loans (book_id INTEGER, reader TEXT, day TEXT);
            INSERT INTO books VALUES (1, 'The Red Kite', 'A1'), (2, 'Easy Python', 'B2'), (3, 'Birds of Goa', 'C1');
            INSERT INTO loans VALUES (2, 'Asha', '2026-11-02'), (2, 'Ben', '2026-11-09'), (1, 'Asha', '2026-11-10'), (2, 'Chen', '2026-12-01'), (3, 'Ben', '2026-12-04');
        """)
    database.close()


def open_to_read(path):
    """Three locks: the file is opened read-only, only reading is allowed, and slow queries are stopped."""
    database = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)
    reading = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
    database.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in reading else sqlite3.SQLITE_DENY)
    return database


def tools_for(database):
    def tables():
        return [row[0] for row in database.execute("SELECT sql FROM sqlite_master WHERE type = 'table'")]

    def query(sql):
        end = time.monotonic() + SECONDS
        database.set_progress_handler(lambda: time.monotonic() > end, 10_000)
        rows = database.execute(sql)
        names = [column[0] for column in rows.description or []]
        return [dict(zip(names, row)) for row in rows.fetchmany(MOST_ROWS)]

    return [Tool(tables, "Shows the tables and their columns."), Tool(query, f"Runs one SELECT. Returns at most {MOST_ROWS} rows.", sql=str)]


def practice(results):
    """Plays the model, with a mistake in its first query. The error and the rows are real."""
    good = "SELECT title, COUNT(*) AS times FROM loans JOIN books ON books.id = loans.book_id GROUP BY title ORDER BY times DESC LIMIT 1"
    if len(results) < 3:
        return [call("tables"), call("query", sql=good.replace("title", "name")), call("query", sql=good)][len(results)]
    return f"{results[2][0]['title']}, borrowed {results[2][0]['times']} times." if isinstance(results[2], list) else "I couldn't work it out."


def main():
    question = sys.argv[1] if len(sys.argv) > 1 else "Which book was borrowed most?"
    path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("library.db")
    if not path.exists():
        if len(sys.argv) > 2:
            sys.exit(f"Can't find {path}")
        make_sample(path)
    print(question)
    print("\n" + work(question, tools_for(open_to_read(path)), RULES, practice, show=print))


if __name__ == "__main__":
    run(main)
