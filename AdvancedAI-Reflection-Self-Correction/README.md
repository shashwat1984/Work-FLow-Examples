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

## The theory

**Learning from the result.** Reflection adds a look back: here is what I did, here is what happened, what should change? The Reflexion paper describes agents that write down what went wrong and use the note in the next attempt. The model itself does not change. Only its input does.

**External evidence matters most.** Research is cautious here. Huang and colleagues found that models often cannot fix their own reasoning when they receive no outside feedback, and sometimes change right answers to wrong ones. This example therefore starts with a real test: the database runs the query.

**Two kinds of mistake.** A query with a wrong column name fails loudly. A query that counts reversed payments runs and returns a neat, wrong table. The error catches the first kind. A critique that compares the query with the question looks for the second.

**Generated code is untrusted.** SQL from a model can delete a table as easily as read it. Checking the text for bad words is weak. The example asks the database engine itself to refuse everything except reading.

**Cost and time.** Calls: one per failed query, two per query that runs. Here at most eight.

**Compared with its neighbours.** Evaluator-Optimizer judges against criteria with no external test. Use Reflection when the work can be run or checked.

| Term | Meaning |
|---|---|
| Ground truth signal | Feedback from outside the model, such as an error or a test result. |
| Critique | A review of meaning, for mistakes that raise no error. |
| Sandbox | A place where code can run without being able to do harm. |
| Silent error | A wrong result that looks right. |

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

The [PDF](Reflection-Self-Correction.pdf) explains the code line by line.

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

What happens in this run:

1. Attempt 1 uses the column 'amount'. SQLite answers 'no such column', which is hard evidence.
2. Attempt 2 runs. GadgetWorld leads with INR 30,000, but that payment was declined. The critique notices.
3. Attempt 3 counts settled payments only. IndiRail leads with INR 9,300, and the answer is accepted.
4. Without the critique, the second answer would have gone into the report.

## Try it yourself

- Read the test that tries DELETE and DROP. Then remove set_authorizer and see which cases fail.
- In live mode, try: python main.py --mode live --question "How much was reversed in November 2026?"

All people, companies, amounts and policies here are fictional.
