# RAG Workflow

**Context, memory and retrieval workflow patterns** | [Printable PDF](RAG-Workflow.pdf) | [All 18 workflows](../README.md)

Find the most relevant passages first, then answer using only those passages, with sources.

![RAG Workflow diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Split documents into passages and index them.
2. Search with keywords and with vectors, then merge the rankings.
3. Give the model the best passages and the question.
4. Check that the answer cites passages that were really retrieved.

## When to use it

- Answers must come from your own documents.
- The documents change often or are too many for one prompt.
- People need to see the source.

## When not to use it

- All the documents fit in one prompt: just include them.
- The answer is a number in a database: use Tool Calling.
- The question needs several linked searches: use Agentic RAG.

## Case study

**In one line:** A customer asks about overseas card charges and gets the answer with the policy section it came from.

A bank's card policies are spread over several documents. Staff and customers want quick answers, but a confident wrong answer about a fee becomes a complaint.

Design decisions in this example:

- If nothing relevant is found, no model call is made and the assistant says so.
- An answer that cites a passage it was not given is blocked.
- The embedder is a small interface. Replace the local one with a real embedding model in production.

Common mistakes to avoid:

- Blaming the model when the search returned the wrong passages. Measure search on its own.
- Cutting documents every 500 characters, through the middle of a rule.
- Always answering, even when nothing relevant was found.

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
| `rag/offline.py` | Simulated model replies used when there is no API key |
| `rag/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_rag.py` | 3 tests, including failure cases |

## Output in offline mode

```text
RAG: card policy assistant  [offline mode]
Indexed 7 passages

--- What are the charges for using my Travel Platinum card overseas? ---
[answered] The Travel Platinum card has a reduced fee of 1.5%.
  cites: ['fees#international-transaction-fee']
  retrieved: ['fees#international-transaction-fee', 'lost_cards#replacement-card', 'fees#cash-withdrawal-fee']

--- How many days do I have to dispute a transaction? ---
[answered] Customers can dispute a transaction within 120 days of the transaction date.
  cites: ['disputes#raising-a-dispute']
  retrieved: ['disputes#raising-a-dispute', 'disputes#provisional-credit', 'lost_cards#reporting-a-lost-card']

--- Is a replacement card free? ---
[answered] The replacement is free once a year, then INR 200.
  cites: ['lost_cards#replacement-card']
  retrieved: ['lost_cards#replacement-card', 'lost_cards#reporting-a-lost-card', 'fees#cash-withdrawal-fee']

--- Can I open a fixed deposit for my daughter? ---
[not_found] I could not find this in the card policies.
  cites: []
  retrieved: []

Model calls: 3
```

Offline replies come from `rag/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

All people, companies, amounts and policies here are fictional.
