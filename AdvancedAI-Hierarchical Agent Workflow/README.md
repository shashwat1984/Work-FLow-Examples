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

All people, companies, amounts and policies here are fictional.
