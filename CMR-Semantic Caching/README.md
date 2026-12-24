# Semantic Caching

**Context, memory and retrieval workflow patterns** | [Printable PDF](Semantic-Caching.pdf) | [All 18 workflows](../README.md)

Save answers and reuse them when a new question means the same thing.

![Semantic Caching diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Skip the cache for personal or time-sensitive questions.
2. Turn the question into a vector and find the closest saved question.
3. Reuse the answer only if it is similar enough and the key details match.
4. Otherwise ask the model and save the new answer with an expiry time.

## When to use it

- Many users ask the same questions in different words.
- Answers are the same for everyone and stay valid for a while.
- Cost or response time is a real problem.

## When not to use it

- Answers depend on who is asking.
- Facts change by the minute.
- Questions are rarely repeated: you pay for the check and gain nothing.

## The theory

**Caching by meaning.** An ordinary cache needs exactly the same question. People rarely type the same sentence twice, so it almost never helps. A semantic cache compares meanings through embeddings, so 'price of the 799 plan' can reuse the answer to 'what does the 799 plan cost'.

**The threshold is a risk decision.** Similarity is a number, and you choose where 'the same' begins. A low threshold gives more hits and more wrong answers. A high one is safer and saves less. A miss costs one model call. A wrong hit gives a customer false information. So choose a careful value and measure it.

**Similar is not equal.** 'The 799 plan' and 'the 999 plan' differ in one token and are close in any embedding, but their answers differ. Similarity cannot be trusted with such details, so the code compares numbers and plan names exactly.

**Keeping a cache honest.** Saved answers become outdated. Three protections are used: an expiry time, a scope that includes the version of the knowledge, and no caching at all for personal questions.

**Cost and time.** Calls: none on a hit and one on a miss. The saving depends on how often questions repeat, so measure that first.

**Compared with its neighbours.** Claude's prompt caching reuses the processed prompt and still writes a new answer. The two can be used together.

| Term | Meaning |
|---|---|
| Hit / miss | The answer was found in the cache, or it was not. |
| Cosine similarity | How closely two vectors point in the same direction. 1 means the same. |
| TTL | Time to live: how long an entry may be used. |
| Scope | The conditions under which an answer may be shared. |
| Cache invalidation | Removing answers that are no longer right. |

## Case study

**In one line:** 'Price of the 799 plan?' reuses the answer to 'What is the cost of the 799 plan?'

An operator's plan questions repeat all day. Reusing answers saves money, but the 799 plan's answer must never be given to someone who asked about the 999 plan.

Design decisions in this example:

- Numbers and plan names must match exactly, however similar the sentences are.
- Questions with 'my' or 'today' skip the cache in both directions.
- Each cache belongs to one language, prompt version and knowledge version. A price change empties it.

Common mistakes to avoid:

- Setting the similarity threshold too low: a wrong hit is worse than a miss.
- Sharing personal answers between users.
- Confusing it with Claude's prompt caching, which reuses the processed prompt and not the answer.

## Run it

The [PDF](Semantic-Caching.pdf) explains the code line by line.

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
| `semantic_caching/cache.py` | The cache itself. A wrong hit is worse than a miss, so every check errs toward a miss |
| `semantic_caching/offline.py` | Simulated model replies used when there is no API key |
| `semantic_caching/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_semantic_caching.py` | 5 tests, including failure cases |

## Output in offline mode

```text
Semantic Caching: plan questions  [offline mode]

SOURCE    SIM  QUESTION
model    0.00  What is the cost of the Infinity 799 plan?
               cache is empty
cache    1.00  Price of Infinity 799 plan?
               same as: What is the cost of the Infinity 799 plan?
model    0.75  What is the cost of the Infinity 999 plan?
               below threshold
model    0.00  How to activate international roaming?
               below threshold
cache    1.00  How do you turn on international roaming?
               same as: How to activate international roaming?
bypass   0.00  How much is my bill for the Infinity 799 plan?
               personal or time-sensitive
cache    1.00  How expensive is the Infinity 799 plan?
               same as: What is the cost of the Infinity 799 plan?

Served from cache: 3 of 7 questions

Model calls: 4
```

Offline replies come from `semantic_caching/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. The first question about the 799 plan is a miss, because the cache is empty. The answer is saved.
2. 'Price of Infinity 799 plan?' is a hit. 'Price' and 'cost' are listed as synonyms.
3. The question about the 999 plan scores 0.75. That is below the threshold, and the number check would refuse it as well.
4. 'How much is my bill' skips the cache, because the answer belongs to one person.
5. Three of the seven questions were served without a model call.

## Try it yourself

- Lower the threshold to 0.5 in cache.py and run again. Which protection still stops the 999 mistake?
- Add the question 'Is roaming free on the family plan?'. Which words count as key details?

All people, companies, amounts and policies here are fictional.
