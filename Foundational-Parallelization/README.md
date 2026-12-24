# Parallelization

**Foundational Agentic AI Workflow Patterns** | [Printable PDF](Parallelization.pdf) | [All 18 workflows](../README.md)

Run independent model calls at the same time, then join the results with code.

![Parallelization diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Sectioning: split the work into parts that do not depend on each other.
2. Voting: ask several assessors the same question from different viewpoints.
3. Run the calls together, with a limit on how many run at once.
4. Join the results with a fixed rule, and decide what a missing result means.

## When to use it

- Parts of the task are independent and speed matters.
- Each part deserves the model's full attention.
- A decision is important enough to want several opinions.

## When not to use it

- One part needs another part's result: use Prompt Chaining.
- You have a tight limit on API calls or budget.
- There is no clear rule for combining answers that disagree.

## The theory

**Two different reasons to go parallel.** Sectioning splits different work between calls to save time and give each part full attention. Voting repeats the same judgement to make it more reliable. This example uses both, one after the other.

**Why voting helps.** If assessors make different mistakes, a majority is right more often than one assessor. The self-consistency paper showed this for reasoning tasks by sampling several answers and keeping the most common one. The condition is important: if all assessors share the same blind spot, voting only repeats it. That is why the three voters here have different viewpoints.

**Threads and waiting.** A model call spends nearly all its time waiting for the network. While one thread waits, Python can start another, so threads work well here. The slowest call sets the total time. This rule changes for heavy calculation, where threads do not help Python much.

**Cost and time.** Calls: seven per merchant (four reviews and three votes). Time: about two calls long, because each group runs together.

**Compared with its neighbours.** Map Reduce is the same idea for many documents. Orchestrator-Worker also runs workers in parallel, but a model chooses them.

| Term | Meaning |
|---|---|
| Sectioning | Different parts of one job, done at the same time. |
| Voting | The same question, answered several times, then counted. |
| Thread pool | A fixed number of workers that take jobs from a queue. |
| Future | A placeholder for a result that is not ready yet. |

## Case study

**In one line:** Four reviewers check a new merchant's identity, finances, website and delivery at the same time.

A card acquirer must decide whether to accept a merchant. Reading four parts of the file one after another is slow, and one overall opinion is easy to get wrong.

Design decisions in this example:

- Sectioning: four reviewers each see only their own part of the file.
- Voting: a strict, a balanced and a commercial assessor rate the combined findings.
- Code counts the votes. If any reviewer fails, the merchant goes to manual review.

Common mistakes to avoid:

- Calling the same prompt three times and treating the answers as independent.
- Losing all results because one call failed.
- Forgetting that parallel work saves time, not money: the number of calls is the same.

## Run it

The [PDF](Parallelization.pdf) explains the code line by line.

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
| `parallelization/models.py` | Typed data passed between steps |
| `parallelization/offline.py` | Simulated model replies used when there is no API key |
| `parallelization/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_parallelization.py` | 3 tests, including failure cases |

## Output in offline mode

```text
Parallelization: merchant onboarding  [offline mode]

--- Sahyadri Books: approve ---
Why: 3 of 3 votes were low risk, none high
  section identity    low     No concerns found
  section financial   low     No concerns found
  section website     low     No concerns found
  section operations  low     No concerns found
  votes   strict=low, balanced=low, commercial=low

--- QuickGadget Deals: decline_recommended ---
Why: 3 of 3 votes were high risk
  section identity    high    Registered name 'QG Trading' differs from bank account name 'R Sharma'
  section financial   high    Chargeback rate is 2.6%; Trading for only 4 months
  section website     medium  No refund policy is published
  section operations  medium  Delivery takes 35 days
  votes   strict=high, balanced=high, commercial=high

--- Konkan Travels: manual_review ---
Why: No clear majority: {'high': 1, 'medium': 1, 'low': 1}
  section identity    low     No concerns found
  section financial   medium  Trading for only 9 months
  section website     medium  No refund policy is published
  section operations  medium  Delivery takes 30 days
  votes   strict=high, balanced=medium, commercial=low

Time in model calls added up: 4.2s | actual time: 1.2s

Model calls: 21
```

Offline replies come from `parallelization/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. Sahyadri Books: all four sections are low, all three votes are low, so it is approved.
2. QuickGadget Deals: the names do not match and chargebacks are 2.6%. All votes are high, so decline is recommended.
3. Konkan Travels: some medium findings. The three viewpoints disagree, so a person reviews it.
4. The last line compares the added-up time of all calls with the real time. The difference is what parallel work saved.

## Try it yourself

- Run python main.py --workers 1 and compare the two times on the last line.
- Add a fifth section, for example 'reputation'. You need a data field, a prompt and an offline handler.

All people, companies, amounts and policies here are fictional.
