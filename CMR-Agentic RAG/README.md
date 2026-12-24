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

## The theory

**When one search is not enough.** 'Do I get free lounge access?' depends on the card, the rule for that card and last quarter's spend. You cannot search for the rule before you know the card. Such questions are called multi-hop: each answer opens the next question.

**Search as a decision.** In plain RAG, code always searches once. Here the model decides whether to search, where and for what. It is an agent whose only tools are searches.

**Grading.** Search returns the closest passages, and the closest are not always useful. The rule for Gold cards looks very similar to the rule for Platinum cards. A cheap grading step removes such look-alikes before they can mislead the answer.

**Knowing when to stop.** There are four endings: answered, gave up, budget reached, or a failed source check. Naming each ending makes the system measurable. If 'budget reached' grows, something has changed.

**Cost and time.** Calls: for each search one decision and usually one grading, plus a last decision and the answer. Three searches cost eight calls.

**Compared with its neighbours.** Plain RAG for simple questions. ReAct for general tools. A router can send easy questions to RAG and hard ones here.

| Term | Meaning |
|---|---|
| Multi-hop question | A question that needs facts from more than one search. |
| Source selection | Choosing which system to ask. |
| Evidence store | The facts kept so far, each with its ID. |
| Search budget | The maximum number of searches for one question. |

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

The [PDF](Agentic-RAG.pdf) explains the code line by line.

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

What happens in this run:

1. Search 1 reads the customer's card type: Travel Platinum.
2. Search 2 uses those words to find the lounge rule: INR 75,000 of spend in the last quarter. The Gold rule is found too, and grading drops it.
3. Search 3 reads the spend. C100 spent INR 42,000, so the answer is no. C300 spent INR 88,000, so the answer is yes.
4. 'Which stocks should I buy?' finds nothing useful, and the agent gives up honestly.

## Try it yourself

- Set max_searches to 2. What does the customer see, and is the message helpful?
- Add a third source, for example branch opening hours. Which description will the model read to choose it?

All people, companies, amounts and policies here are fictional.
