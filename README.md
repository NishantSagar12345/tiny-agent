# tiny-agent

A small AI agent that answers questions using two safe tools: a calculator, and a reader for files in `notes/`.
I made it to learn the **agent loop**: the model picks a tool, code runs it, the result goes back, and this repeats
until the model answers or reaches a step limit. It is built with LangGraph.

## How it works

```
START --> model --> should_continue? --"end"--> END
            ^              |
            |           "tools"
            |              v
            +--------- tools node (adds 1 to steps)
```

- The model only asks for a tool. The code decides whether to run it.
- The calculator accepts only numbers, `+ - * /` and brackets.
- The note reader cannot open files outside `notes/`.

## Run it

You need Python 3.12 or newer. The real run also needs [Claude Code](https://claude.com/claude-code), signed in, and
uses some of your Claude usage. These commands are for Git Bash on Windows:

```
python3 -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe -m unittest
./.venv/Scripts/python.exe agent.py "What will pizza cost for 3 people? Check the menu."
```

The tests use a fake model, so they are free.

## Example output

From a real run:

```
[user] What will pasta cost for 4 people? Check the menu.
[assistant] {"tool": "read_note", "input": "menu.txt"}
[tool] Result: Dinner menu
Pasta: 350 rupees per person
Pizza: 450 rupees per person
[assistant] {"tool": "calculator", "input": "4 * 350"}
[tool] Result: 1400
[assistant] {"answer": "Pasta for 4 people will cost 1400 rupees (350 rupees per person)."}

Answer: Pasta for 4 people will cost 1400 rupees (350 rupees per person).
```

## What I learned

In my own words:

> An ai agent is a program that uses an llm to execute complex tasks. It works by using different harnesses such as
> tools, retrievers to recieve information or context. Based on the info they perform any task.

## Limitations

- It has only two tools and one sample note.
- It remembers nothing between runs.
- The model can still misread a note or give a wrong answer.
- It has been tried only on Windows, with a few real runs.

## Who made what

Built with Claude Code. Claude wrote the code and the tests, including the stop decision (`should_continue`).
I wrote: the "What I learned" summary. I also chose LangGraph and suggested using a counter in the state to stop the loop.
