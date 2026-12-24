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

## The theory

**Open-book answers.** A model knows what was in its training data. It does not know your bank's fee table, and it may answer anyway. RAG turns the task into an open-book exam: find the right page first, then answer from it. The name comes from the 2020 paper by Lewis and colleagues.

**Two kinds of search.** Keyword search (BM25) scores documents by shared words, and gives rare words more weight. It is excellent for product names and codes. Vector search turns text into numbers so that similar texts are close together, which helps when the wording differs. Each fails where the other is strong, so many systems use both.

**Merging rankings.** The two methods give scores on different scales, so the scores cannot be added. Reciprocal rank fusion uses only positions: each list gives a document 1 / (60 + position) points. A document near the top of both lists wins.

**Grounding.** The prompt says 'answer only from these passages', but a prompt is a request, not a guarantee. This code also checks that every cited source was really retrieved. That proves the source is real. It does not prove that the sentence matches the source, which needs evaluation.

**Cost and time.** Calls: one, or none when nothing relevant is found. Most of the cost is the passages in the prompt.

**Compared with its neighbours.** Agentic RAG searches several times. Query Transformation improves the search. Tool Calling suits exact data in a database.

| Term | Meaning |
|---|---|
| Chunk | A piece of a document that is searched and quoted as one unit. |
| Embedding | A list of numbers that represents a text, so that texts can be compared. |
| Hybrid search | Keyword and vector search together. |
| Top k | How many passages are given to the model. |
| Hallucination | A confident statement with no support in the source. |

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

The [PDF](RAG-Workflow.pdf) explains the code line by line.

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

What happens in this run:

1. The program indexes seven passages from three policy files.
2. 'Charges for my card overseas': the policy says 'international' and 'fee'. The synonym list connects the words, and the answer is 1.5%.
3. 'How many days to dispute': answered with 120 days and the ID of the source section.
4. 'Can I open a fixed deposit': nothing in the card policies is close enough, so the assistant says so without a model call.

## Try it yourself

- Add your own policy file to data/policies and ask a question about it. Every '## ' heading becomes one passage.
- Set min_similarity to 0. What happens to the fixed deposit question?

All people, companies, amounts and policies here are fictional.
