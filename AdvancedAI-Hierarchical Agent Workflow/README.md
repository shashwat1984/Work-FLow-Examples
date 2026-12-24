# Hierarchical Agent Workflow

**Advanced Agentic AI Workflow Patterns** | [Printable PDF](Hierarchical-Agent-Workflow.pdf) | [All 18 workflows](../README.md)

Manager agents split work downward level by level, and short summaries travel back up.

![Hierarchical Agent Workflow diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. The top agent splits the goal between its direct reports.
2. Each lead splits its part again for its own specialists.
3. Specialists do the work and report effort and blockers.
4. Each level summarises for the level above.

## When to use it

- The job is too large for one orchestrator to keep in view.
- The work divides naturally into teams and sub-teams.
- Each level needs a different amount of detail.

## When not to use it

- One level of workers is enough: use Orchestrator-Worker.
- Specialists in different branches must talk to each other often.
- Details lost in a summary would be dangerous.

## The theory

**Managing attention.** A model reads everything in its prompt, but long prompts are harder to use well. The 'Lost in the Middle' paper found that the models it tested used information in the middle of long inputs less reliably. A hierarchy keeps each prompt short: a manager sees a few summaries and never the full detail.

**Down and up.** Two things flow through the tree. Objectives go down and become more specific at each level. Reports go up and become shorter. A project manager will recognise a work breakdown structure and its status reports.

**What summaries lose.** Every summary drops something. If a blocker is lost at the second level, the director never hears of it. The code therefore carries blockers and effort upward as data, next to the written summary. The text can be imperfect. The facts cannot.

**Recursion.** Every node follows the same rule: a specialist works, and a manager delegates to children and then summarises. One function that calls itself can handle a tree of any size.

**Cost and time.** Calls: two per manager and one per specialist. This tree has four managers and five specialists: 13 calls.

**Compared with its neighbours.** Orchestrator-Worker is a tree with one manager. Start there, and add a level only when the manager's prompt becomes too large.

| Term | Meaning |
|---|---|
| Delegation | Turning one objective into separate objectives for direct reports. |
| Roll-up | Combining results from the level below. |
| Leaf | A node without children: a specialist who does the work. |
| Span of control | How many direct reports a manager has. |

## Case study

**In one line:** A programme director agent plans a billing migration through three leads and five specialists.

A telecom operator is moving four million accounts to a new billing platform. The director needs total effort and blockers, not every technical detail.

Design decisions in this example:

- Every level returns the same report shape, so the tree can have any depth.
- A manager sees only its direct reports' summaries, which keeps each prompt small.
- Blockers are carried up by code, so no summary can lose one.

Common mistakes to avoid:

- Copying an organisation chart when two levels would do.
- Trusting summaries to carry critical facts such as blockers or totals.
- Letting a manager give work to agents outside its own team.

## Run it

The [PDF](Hierarchical-Agent-Workflow.pdf) explains the code line by line.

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
| `hierarchical/models.py` | Typed data passed between steps |
| `hierarchical/offline.py` | Simulated model replies used when there is no API key |
| `hierarchical/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_hierarchical.py` | 4 tests, including failure cases |

## Output in offline mode

```text
Hierarchical Agents: billing migration programme  [offline mode]
Objective: Move all postpaid customers to the new billing platform by June 2027

programme_director [125 days]
  Covers technology lead, operations lead, change lead; 125 days in total. Blocked: The CRM vendor has not confirmed its test slot.
    technology_lead [75 days]
      Covers data migration, integration; 75 days in total. Blocked: The CRM vendor has not confirmed its test slot.
        data_migration [45 days]
          Move 4 million accounts in three waves with reconciliation
        integration [30 days]
          Connect the new billing engine to CRM and payments
    operations_lead [40 days]
      Covers contact centre, bill operations; 40 days in total. No blockers.
        contact_centre [15 days]
          Train 200 agents and prepare scripts
        bill_operations [25 days]
          Run old and new bills side by side for one cycle
    change_lead [10 days]
      Covers communications; 10 days in total. No blockers.
        communications [10 days]
          Tell customers about the new bill format in four languages

For the steering committee: 
  BLOCKER: The CRM vendor has not confirmed its test slot

Model calls: 13
```

Offline replies come from `hierarchical/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. The director splits the billing migration between technology, operations and change.
2. Each lead splits its part again. Five specialists estimate their work.
3. Technology reports 45 + 30 = 75 days, operations 40 and change 10. The total is 125.
4. The integration specialist's blocker reaches the director unchanged and appears in the steering committee list.

## Try it yourself

- Add a 'legal' specialist under change_lead in data/programme.json and in offline.py. No workflow code should change.
- Print the prompt that the director receives when summarising. Can you find any specialist detail in it?

All people, companies, amounts and policies here are fictional.
