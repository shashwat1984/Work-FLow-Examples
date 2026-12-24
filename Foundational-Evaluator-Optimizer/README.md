# Evaluator-Optimizer

**Foundational Agentic AI Workflow Patterns** | [Printable PDF](Evaluator-Optimizer.pdf) | [All 18 workflows](../README.md)

One call writes, a second call judges against clear criteria, and the loop repeats until it passes.

![Evaluator-Optimizer diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. The writer produces a first version.
2. Code checks the fixed rules. An evaluator scores the rest and gives specific feedback.
3. The writer revises using that feedback.
4. Stop on a pass, on no progress or at the attempt limit. Return the best version.

## When to use it

- You can state what good looks like.
- Feedback from a careful human would clearly improve the result.
- Quality matters more than speed.

## When not to use it

- The first attempt is usually good enough.
- The criteria are vague, so scores move at random.
- Users are waiting: each round adds two calls.

## The theory

**Writing and judging are different jobs.** People edit better than they write a perfect first draft, and models behave in a similar way. A separate evaluator, with its own prompt and criteria, notices problems that the writer passed over. The Self-Refine paper reported gains from this feedback loop on several tasks.

**Feedback must be usable.** 'Score: 2 out of 5' does not tell the writer what to do. 'Say what is not working in plain words' does. The quality of the feedback limits the quality of the loop.

**Knowing when to stop.** A loop without an end can cost any amount. This one has three exits: the text passes, the score has stopped improving, or the attempt limit is reached. Scores do not always rise, so the loop remembers every attempt and returns the best.

**Rules before opinions.** Length and required details have a right answer, so code checks them. The model scores only what needs judgement. A high opinion can never cancel a broken rule.

**Cost and time.** Calls: two per attempt, so eight at most here. Time: the sum of all attempts.

**Compared with its neighbours.** Reflection tests work against something real, such as a database. This pattern judges it against criteria.

| Term | Meaning |
|---|---|
| Rubric | Written criteria with a scale, so that scores mean the same thing each time. |
| Optimizer | The writer, which improves the text using feedback. |
| Convergence | Scores stop changing because the text is as good as it will get. |
| LLM as judge | Using a model to score another model's output. |

## Case study

**In one line:** An outage SMS is rewritten until it is clear, polite, under 300 characters and has the fix time.

During an outage, engineers write messages customers do not understand. The operator wants an SMS that is accurate, kind and short.

Design decisions in this example:

- Length, reference number and fix time are checked by code. Only clarity and empathy need a model.
- A high score from the evaluator cannot override a broken rule.
- The loop returns the best attempt, which is not always the last.

Common mistakes to avoid:

- Using the same prompt to write and to judge.
- Feedback such as 'make it better', which the writer cannot act on.
- Having no attempt limit.

## Run it

The [PDF](Evaluator-Optimizer.pdf) explains the code line by line.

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
| `evaluator_optimizer/models.py` | Typed data passed between steps |
| `evaluator_optimizer/offline.py` | Simulated model replies used when there is no API key |
| `evaluator_optimizer/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_evaluator_optimizer.py` | 4 tests, including failure cases |

## Output in offline mode

```text
Evaluator-Optimizer: outage SMS  [offline mode]

--- Attempt 1: score 0, revise ---
Home broadband degradation detected in Baner and Aundh, Pune since 9:10 am. Engineers engaged.
  feedback: Include the reference INC-7781
  feedback: Include the expected fix time: 2:00 pm today
  feedback: Use plain words: say what is not working

--- Attempt 2: score 3.5, revise ---
Home broadband is not working in Baner and Aundh, Pune since 9:10 am. Ref INC-7781. We expect to fix it by 2:00 pm today.
  feedback: Add a short apology and tell the reader what to do meanwhile

--- Attempt 3: score 4.5, PASS ---
We are sorry: Home broadband is not working in Baner and Aundh, Pune since 9:10 am. Ref INC-7781. We expect to fix it by 2:00 pm today. Until then, mobile data on your account is free to use.

Stopped because: passed. Best attempt: 3

Model calls: 6
```

Offline replies come from `evaluator_optimizer/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. Attempt 1 says 'Home broadband degradation detected'. It lacks the reference and fix time, and the wording is technical.
2. Attempt 2 uses plain words and adds both facts. The rules pass, but the tone is cold.
3. Attempt 3 adds an apology and tells customers what to do meanwhile. It passes.
4. The loop stops at once. The fourth attempt is never made.

## Try it yourself

- Run python main.py --max-attempts 2. Which attempt is returned, and does it pass?
- Add a third score, 'accuracy', to the Evaluation model and to the pass rule.

All people, companies, amounts and policies here are fictional.
