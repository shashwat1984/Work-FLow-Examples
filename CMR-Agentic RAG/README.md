# Agentic RAG

**Context, memory and retrieval workflow patterns** | [Printable PDF](Agentic-RAG.pdf) | [All 18 workflows](../README.md)

The model decides where to search, judges what it found, and searches again until it has enough.

![Agentic RAG diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Decide which fact is missing and which source has it.
2. Search that source.
3. Grade the results and keep only what helps.
4. Repeat until the evidence is enough or the budget is used, then answer with sources.

## When to use it

- The question joins facts from different places.
- The second search depends on the first result.
- You have several sources and the right one varies.

## When not to use it

- One search usually finds the answer: plain RAG is faster and cheaper.
- You need an instant reply.
- The sources cannot be described clearly enough to choose between them.

## Case study

**In one line:** 'Can I use the lounge for free?' needs the customer's card, the lounge rule and last quarter's spend.

Two customers with the same card ask the same question and must get different answers, because one spent enough last quarter. No single document contains the answer.

Design decisions in this example:

- The agent sees only the signed-in customer's record.
- A grading step drops results that look similar but do not help.
- A limit on searches, and an honest 'I could not find this' when the sources run out.

Common mistakes to avoid:

- Having no search limit, so a hard question becomes an expensive one.
- Keeping every result, which fills the prompt with noise.
- Using it for simple questions that one search answers.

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
| `agentic_rag/offline.py` | Simulated model replies used when there is no API key |
| `agentic_rag/sources.py` | Two very different sources behind one interface: documents and customer records |
| `agentic_rag/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_agentic_rag.py` | 5 tests, including failure cases |

## Output in offline mode

```text
Agentic RAG: benefit eligibility  [offline mode]

--- C100: Can I use the airport lounge for free this quarter? ---
  search 1: customer_record('card_product') to learn which card the customer has -> kept ['customer_record#card_product']
  search 2: policies('Travel Platinum lounge access spend') to learn the lounge rule -> kept ['lounge#platinum-lounge-access']
  search 3: customer_record('spend_last_quarter_inr') to learn whether the spend rule is met -> kept ['customer_record#spend_last_quarter_inr']
[answered] Not this quarter: you do not have lounge access. The rule needs INR 75,000 of spend in the last quarter, and you spent INR 42,000.

--- C300: Can I use the airport lounge for free this quarter? ---
  search 1: customer_record('card_product') to learn which card the customer has -> kept ['customer_record#card_product']
  search 2: policies('Travel Platinum lounge access spend') to learn the lounge rule -> kept ['lounge#platinum-lounge-access']
  search 3: customer_record('spend_last_quarter_inr') to learn whether the spend rule is met -> kept ['customer_record#spend_last_quarter_inr']
[answered] Yes, you have lounge access. The rule needs INR 75,000 of spend in the last quarter, and you spent INR 88,000.

--- C100: Which stocks should I buy? ---
  search 1: policies('Which stocks should I buy?') to learn a matching rule -> kept nothing
[gave_up] I could not find enough information to answer this.

Model calls: 18
```

Offline replies come from `agentic_rag/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

All people, companies, amounts and policies here are fictional.
