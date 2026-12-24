# Prompt Chaining

**Foundational Agentic AI Workflow Patterns** | [Printable PDF](Prompt-Chaining.pdf) | [All 18 workflows](../README.md)

Split one big task into fixed steps. Each step's output feeds the next, with checks in between.

![Prompt Chaining diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Break the task into small steps that always run in the same order.
2. Give each step its own short prompt and a typed output.
3. Put a gate between steps: ordinary code that checks the output.
4. Stop early, or redo one step, when a gate fails.

## When to use it

- The steps are known in advance and rarely change.
- One large prompt keeps missing parts of the job.
- You need to check the work in the middle, not only at the end.

## When not to use it

- One prompt already does the job well.
- The order of steps depends on the input: use Routing or a State Machine.
- Every second counts: steps run one after another, so delays add up.

## The theory

**Divide the work.** A long prompt asks a model to read, judge, decide and write in one pass. Each extra instruction competes with the others, and one missed detail spoils the result. A chain gives each call one job, so its prompt is short and its output is easy to check. This is the same idea as splitting a large function into small ones.

**Why gates matter.** Errors multiply along a chain. If each of three steps is right 95% of the time, all three are right only about 86% of the time. A gate breaks this multiplication: it catches a bad output before the next step builds on it. A gate can be strict because it is code, and code gives the same answer every time.

**Typed hand-offs.** Steps pass data, not paragraphs. When step 1 must return an amount, a merchant and a reason from a fixed list, step 2 never has to interpret prose. A missing field fails at the point where the mistake was made, which makes problems easy to trace.

**Cost and time.** Calls: one per step, plus retries. Time: the sum of all steps, because each waits for the one before.

**Compared with its neighbours.** Routing chooses one path out of several. A State Machine allows loops and waiting. A chain has one straight path.

| Term | Meaning |
|---|---|
| Gate | A code check between two steps that decides: continue, retry or stop. |
| Schema | The exact fields and types a model's reply must have. |
| Fail fast | Stop at the first sign of a problem instead of paying for later steps. |
| Bounded retry | Trying again, but only a fixed number of times. |

## Case study

**In one line:** A bank extracts the facts from a dispute, checks them against its ledger, then drafts the reply letter.

A card customer writes in about a purchase that never arrived. The bank needs an acknowledgement letter that is factually right, asks for missing evidence and promises nothing it should not.

Design decisions in this example:

- Gate 1 compares the amount with the ledger and checks the 120-day limit. If it fails, no money is spent on drafting.
- Gate 2 rejects letters that show a full card number, omit the case ID or promise a refund.
- One redraft is allowed, with the exact problems listed. After that a person must look.

Common mistakes to avoid:

- Asking a model to check something that code can check exactly.
- Passing free text between steps instead of typed data.
- Letting an early mistake flow through because there is no gate.

## Run it

The [PDF](Prompt-Chaining.pdf) explains the code line by line.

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
| `prompt_chaining/models.py` | Typed data passed between steps |
| `prompt_chaining/offline.py` | Simulated model replies used when there is no API key |
| `prompt_chaining/prompts.py` | The prompt for each step |
| `prompt_chaining/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_prompt_chaining.py` | 4 tests, including failure cases |

## Output in offline mode

```text
Prompt Chaining: card dispute letter  [offline mode]

--- DSP-10421: completed ---
Dear Meera Kulkarni,

We have registered your dispute under case DSP-10421 for INR 7,499.00 at HomeKart Online, on your card ending 4417.
Please send us: Messages exchanged with the merchant.
We will write to you when our review is complete.

Card Disputes Team

--- DSP-10422: stopped ---
Stopped at gate_1_facts
  - Claimed amount 19990.00 does not match ledger amount 1999.00
  - Reported 203 days after the transaction (limit 120)

Steps run: extract_facts -> assess -> draft_letter -> draft_letter -> extract_facts

Model calls: 5
```

Offline replies come from `prompt_chaining/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. DSP-10421: the statement says Rs 7,499 and the ledger agrees, so gate 1 passes.
2. The first draft says 'Your money will be refunded shortly'. The simulator does this on purpose. Gate 2 rejects it.
3. The second draft removes the promise and passes.
4. DSP-10422: the customer wrote Rs 19,990 but the ledger shows Rs 1,999, and the report is late. Gate 1 stops the chain after one model call.

## Try it yourself

- Change the statement in data/dispute_valid.json so that the amount is wrong. Which steps still run?
- Add a rule to check_letter that limits the letter to 180 words, then write a test for it.

All people, companies, amounts and policies here are fictional.
