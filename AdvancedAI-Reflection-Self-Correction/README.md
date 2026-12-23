# Reflection/Self-Correction

**Advanced Agentic AI Workflow Patterns** | [Printable PDF](Reflection-Self-Correction.pdf) | [All 18 workflows](../README.md)

The model tests its own work against real feedback, finds what is wrong and fixes it.

![Reflection/Self-Correction diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Write a first attempt.
2. Test it against something real: run the code, query or validation.
3. If it fails, use the error. If it runs, review whether it answers the question.
4. Fix the cause and try again, up to a limit.

## When to use it

- The work can be tested: code, SQL, calculations, structured data.
- Mistakes are common but easy to fix once seen.
- A wrong answer costs more than a slower one.

## When not to use it

- Nothing external can confirm whether the work is right.
- The model repeats the same mistake: improve the prompt or the context.
- A separate judge with clear criteria fits better: use Evaluator-Optimizer.

## Case study

**In one line:** An analyst agent writes SQL, reads the database error, fixes it, then notices that refunds were counted.

A payments manager asks for the top merchants by card spend. The first query uses a wrong column name. The second runs but counts reversed and declined payments, a mistake that no error message reveals.

Design decisions in this example:

- Database errors are hard evidence and are fed back word for word.
- A separate critique looks for mistakes that run without an error.
- SQLite itself blocks writes and stops runaway queries. Generated SQL is never trusted.

Common mistakes to avoid:

- Relying only on 'please check your work', with no real test.
- Returning the last attempt as if it had been accepted.
- Running generated code without a sandbox.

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
| `reflection/database.py` | A read-only SQLite sandbox. Generated SQL is untrusted code and is treated that way |
| `reflection/offline.py` | Simulated model replies used when there is no API key |
| `reflection/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_reflection.py` | 3 tests, including failure cases |

## Output in offline mode

```text
Reflection: self-correcting SQL analyst  [offline mode]

Question: Which three merchants had the highest card spend in November 2026?

--- Attempt 1: first attempt ---
SELECT merchant, SUM(amount) AS total_inr FROM transactions WHERE txn_date LIKE '2026-11-%' GROUP BY merchant ORDER BY total_inr DESC LIMIT 3
  database error: no such column: amount

--- Attempt 2: Used the real column name amount_inr ---
SELECT merchant, SUM(amount_inr) AS total_inr FROM transactions WHERE txn_date LIKE '2026-11-%' GROUP BY merchant ORDER BY total_inr DESC LIMIT 3
  {'merchant': 'GadgetWorld', 'total_inr': 30000.0}
  {'merchant': 'HomeKart Online', 'total_inr': 16500.0}
  {'merchant': 'IndiRail', 'total_inr': 9300.0}
  critique: REVERSED and DECLINED rows are included, so spend is overstated

--- Attempt 3: Counted settled payments only ---
SELECT merchant, SUM(amount_inr) AS total_inr FROM transactions WHERE txn_date LIKE '2026-11-%' AND status = 'SETTLED' GROUP BY merchant ORDER BY total_inr DESC LIMIT 3
  {'merchant': 'IndiRail', 'total_inr': 9300.0}
  {'merchant': 'HomeKart Online', 'total_inr': 7500.0}
  {'merchant': 'StreamFlix', 'total_inr': 649.0}

Accepted.

Model calls: 5
```

Offline replies come from `reflection/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

All people, companies, amounts and policies here are fictional.
