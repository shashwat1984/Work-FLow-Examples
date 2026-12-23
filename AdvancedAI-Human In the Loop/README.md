# Human In the Loop

**Advanced Agentic AI Workflow Patterns** | [Printable PDF](Human-In-the-Loop.pdf) | [All 18 workflows](../README.md)

The agent prepares the action. A person approves, changes or rejects it before it happens.

![Human In the Loop diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. The agent proposes an action and gives its reason.
2. A policy in code decides whether a person must approve.
3. The request is saved, and the program can stop.
4. A person decides later. The action runs once and is logged.

## When to use it

- Actions involve money, customers, law or safety.
- The agent is new and has not earned trust yet.
- A regulator or auditor will ask who approved it.

## When not to use it

- Actions are harmless and easy to undo.
- There are so many requests that people approve without reading.
- The answer is needed in seconds.

## Case study

**In one line:** Small goodwill credits are paid automatically. Larger ones wait for a supervisor.

Agents propose goodwill credits for telecom outages. Small amounts should not need a manager. Large ones must, even if a complaint contains text that tries to trick the model.

Design decisions in this example:

- Up to INR 500 is approved by policy. The INR 10,000 maximum is enforced in code.
- Requests are stored in SQLite, so an approval can arrive days later in another process.
- Nobody can approve their own request, and two reviewers cannot both decide the same one.

Common mistakes to avoid:

- Keeping the waiting request only in memory.
- Asking for approval of everything, until people stop reading.
- Showing the reviewer the proposal without the reason or the evidence.

## Run it

First do the one-time setup in the [main README](../README.md#quick-start). Then, from this directory:

```bash
python main.py                  # uses Claude if a key is set, otherwise runs offline
python main.py --mode offline   # never calls Claude
python main.py --mode live      # always calls Claude
python main.py --help           # all options
```

Run only this example's tests:

```bash
pytest .
```

## Files

| File | Purpose |
|---|---|
| `main.py` | Command line entry point: run this |
| `human_in_the_loop/offline.py` | Simulated model replies used when there is no API key |
| `human_in_the_loop/store.py` | Durable storage. An approval can take days, so nothing important lives only in memory |
| `human_in_the_loop/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_human_in_the_loop.py` | 6 tests, including failure cases |

## Output in offline mode

```text
Human in the Loop: goodwill credit approval  [offline mode]

--- Agent proposes ---
#1 PAID: proposed INR 400, final INR 400. Service was unavailable for 1 day(s).
#2 PENDING: proposed INR 2400. Service was unavailable for 6 day(s).
#3 PENDING: proposed INR 1600. Service was unavailable for 4 day(s).

--- Later, a person reviews ---
asha tries to approve #2: You cannot approve or reject your own request
#2 PAID: proposed INR 2400, final INR 2000. Service was unavailable for 6 day(s).
#3 REJECTED: proposed INR 1600. Service was unavailable for 4 day(s).

--- Audit trail for #2 ---
agent: proposed INR 2400
vikram: approved INR 2000 (amount changed)
system: paid INR 2000

Model calls: 3
```

Offline replies come from `human_in_the_loop/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

All people, companies, amounts and policies here are fictional.
