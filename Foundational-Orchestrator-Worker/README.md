# Orchestrator-Worker

**Foundational Agentic AI Workflow Patterns** | [Printable PDF](Orchestrator-Worker.pdf) | [All 18 workflows](../README.md)

One model studies the request, decides the subtasks, gives them to workers and combines the results.

![Orchestrator-Worker diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. The orchestrator reads the request and writes a plan of subtasks.
2. Code checks the plan: size, allowed workers, no repeats.
3. Workers do their subtasks in parallel, each with a narrow role.
4. A final call combines the reports. Code does the arithmetic.

## When to use it

- You cannot know the subtasks until you see the request.
- The size of the job varies a lot from one request to the next.
- Subtasks need different expertise.

## When not to use it

- The subtasks are always the same: use Parallelization, which is cheaper and easier to predict.
- The task is small enough for one call.
- You need the exact same process each time for audit reasons.

## Case study

**In one line:** A lead architect agent decides which specialists must assess a change to a payments platform.

A change board receives everything from card tokenisation to a new SMS text. The first needs five specialist assessments. The second needs one. A fixed checklist wastes effort on one or misses risk on the other.

Design decisions in this example:

- The plan is a proposal: code removes repeats and limits it to five subtasks.
- Total effort and the list of blockers are calculated by code, not by the model.
- A worker that fails is named in the result, so the board knows what is missing.

Common mistakes to avoid:

- Letting the orchestrator create any number of subtasks.
- Writing instructions that make sense only to someone who saw the whole plan.
- Using a strong model for every worker when only the planner needs it.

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
| `orchestrator_worker/models.py` | Typed data passed between steps |
| `orchestrator_worker/offline.py` | Simulated model replies used when there is no API key |
| `orchestrator_worker/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_orchestrator_worker.py` | 4 tests, including failure cases |

## Output in offline mode

```text
Orchestrator-Worker: change impact assessment  [offline mode]

--- Tokenise saved cards at checkout ---
Plan: 5 worker(s). The request touches 5 area(s).
  1-security            8 days  Token vault keys need a rotation plan; Card numbers must leave the logs
  2-integration        12 days  The gateway API version must be upgraded first  BLOCKER
  3-customer_impact     2 days  Customers will see new wording
  4-compliance          4 days  Update the PCI DSS scope document
  5-testing             6 days  Run regression on checkout and refunds
Summary: Do not start yet. Clear this first: The gateway API version must be upgraded first. Estimated effort is 32 days.

--- Reword the payment-success SMS ---
Plan: 1 worker(s). The request touches 1 area(s).
  1-customer_impact     2 days  Customers will see new wording
Summary: Recommended to proceed. Estimated effort is 2 days, with no blockers.

Model calls: 10
```

Offline replies come from `orchestrator_worker/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

All people, companies, amounts and policies here are fictional.
