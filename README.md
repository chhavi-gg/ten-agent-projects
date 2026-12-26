# Ten AI Agent Projects

![Ten projects from a guessing game to a control room for an agent](docs/cover.jpg)

Ten small projects that show what an AI agent really is: a model, some tools and a loop. No framework, just short Python files you can read. Every one runs **without a key**, using example replies.

| Before you start | |
| --- | --- |
| **Who it's for** | People who can read simple Python and want to see what agents do at work |
| **Know first** | Simple Python. [Agent From Scratch](https://github.com/chhavi-gg/agent-from-scratch) first helps |
| **Why it matters** | An agent looks things up and gets things done, so mistakes matter more. These projects show both sides |
| **At the end** | Ten agents, from a guessing game to one with a control room |
| **Time and cost** | 30 to 90 minutes each, free with the example replies |

## Start

You need [Python](https://www.python.org/downloads/) 3.10 or newer.

```bash
git clone https://github.com/chhavi-gg/ten-agent-projects.git
cd ten-agent-projects
python 1_guess_number.py 73
```

To use the real model, [get a Gemini key](https://aistudio.google.com/apikey) and set it. On Mac or Linux: `export GEMINI_API_KEY="your key"`. In PowerShell: `$env:GEMINI_API_KEY = "your key"`. An agent makes many requests for one job, and real ones can cost money, so check the [price list](https://ai.google.dev/gemini-api/docs/pricing). The loop that every project shares is in [kit.py](kit.py).

## Basic

### 1. Guess a number

![How it works](docs/1.jpg)

```bash
python 1_guess_number.py 73
```

**You learn:** An agent is a loop: think, use a tool, read the result, try again. [Read the code](1_guess_number.py)

### 2. Find things in files

![How it works](docs/2.jpg)

```bash
python 2_file_finder.py "Who repaired the projector?" data/office
```

**You learn:** Give small tools, and lock them to one folder. [Read the code](2_file_finder.py)

### 3. Read a web page

![How it works](docs/3.jpg)

```bash
python 3_web_reader.py
```

It starts with a practice page. With a key, add a question and an address: `python 3_web_reader.py "What does a ticket cost?" https://example.com`.

**You learn:** A page can hide orders for your agent. Treat it as something to read, never to obey. [Read the code](3_web_reader.py)

## Middle

### 4. Remember me

![How it works](docs/4.jpg)

```bash
python 4_remember_me.py "I'm allergic to peanuts"
```

Then ask `python 4_remember_me.py "Can I eat a satay?"`.

**You learn:** Memory is a file. The agent decides what to save, and you can open it and delete it. [Read the code](4_remember_me.py)

### 5. Plan a picnic

![How it works](docs/5.jpg)

```bash
python 5_picnic_planner.py "A picnic for 6 people, under 1500 rupees"
```

**You learn:** For longer jobs, let the agent keep a list, and let code check the total. [Read the code](5_picnic_planner.py)

### 6. Draft email replies

![How it works](docs/6.jpg)

```bash
python 6_email_drafts.py
```

**You learn:** Anything others will see needs your yes. This agent has no tool to send at all. [Read the code](6_email_drafts.py)

### 7. Ask a database

![How it works](docs/7.jpg)

```bash
python 7_ask_database.py "Which book was borrowed most?"
```

**You learn:** Don't ask the agent to be careful. Open the database so that it can only read. [Read the code](7_ask_database.py)

## Advanced

### 8. A team of three

![How it works](docs/8.jpg)

```bash
python 8_team.py "how honeybees share directions"
```

**You learn:** One finds facts, one writes, one checks. Each sees only what it needs. [Read the code](8_team.py)

### 9. Share tools through MCP

![How it works](docs/9.jpg)

```bash
python 9_tool_server.py "Borrow a Vision, or a Pico if there's none"
```

The tools are in [headset_server.py](headset_server.py).

**You learn:** MCP is a common plug. Write a tool once, and any app that speaks MCP can use it. [Read the code](9_tool_server.py)

### 10. A control room

![How it works](docs/10.jpg)

```bash
python 10_control_room.py
```

Then open `http://localhost:8000`.

**You learn:** Everything together: watch each step, say yes or no, and stop it at any time. [Read the code](10_control_room.py)

## If something goes wrong

| What you see | What to do |
|---|---|
| The key doesn't work | Set it in the same window you run Python in, with no spaces around it. |
| "I stopped because…" | That's a limit doing its job. Ask for something smaller. |
| It asks a question and waits | Type `y` or `n`. It never acts without your answer. |

## Good to know

- The code is tested with written replies, not with a paid key yet. If a step fails for you, please open an issue.
- Project 9 follows MCP version 2026-07-28 and works with the official `mcp` package in both directions.

## Three ideas to try

- **Easy:** Change project 5 to plan a trip in your own city.
- **Medium:** Give project 6 five real kinds of email you get, with names removed.
- **Harder:** Add a rule to project 10 that stops the agent when it spends too much, and prove that it works.

## Where this is used at work

Drafting replies, asking a database and passing work between helpers are typical agent jobs in support, sales and operations.

## Next step

Learn which design fits which problem in [Agent Patterns](https://github.com/chhavi-gg/agent-patterns), then test yours with [Agent Evals](https://github.com/chhavi-gg/agent-evals). The whole route is in [the AI path](https://github.com/chhavi-gg/agentic-ai-learning-path).

## Check your changes

```bash
python -m unittest
```

Next: [Agent Patterns](https://github.com/chhavi-gg/agent-patterns) · [MCP Server Starter](https://github.com/chhavi-gg/mcp-server-starter) · [MIT licence](LICENSE)
