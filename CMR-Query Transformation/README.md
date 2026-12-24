# Query Transformation

**Context, memory and retrieval workflow patterns** | [Printable PDF](Query-Transformation.pdf) | [All 18 workflows](../README.md)

Improve the question before searching, so that search can find what the user means.

![Query Transformation diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Rewrite: use the documents' own words.
2. Multi-query: search several phrasings.
3. Decompose: split a double question into parts.
4. HyDE: write a possible answer and search with it. Then merge all rankings.

## When to use it

- Users write slang, short forms or incomplete questions.
- Search misses documents that you know exist.
- Questions often contain two topics.

## When not to use it

- Search already finds the right passages.
- Users type exact codes or product names.
- The extra model call makes search too slow.

## The theory

**The vocabulary gap.** Customers write 'my net is crawling'. The help page says 'mobile data speed reduced'. They share no useful word, so keyword search fails although the page exists. The problem is not the index and not the answer. It is the question.

**Four remedies.** Rewriting translates the question into official terms. Multi-query tries several wordings and raises the chance that one matches. Decomposition separates two topics that would pull the search in two directions. HyDE writes an imaginary answer, because an answer looks more like the target page than a question does.

**HyDE and truth.** The HyDE text may be wrong, and that is acceptable, because it is used only to find real pages. The paper by Gao and colleagues makes this point and uses it with vector search. This example uses keyword search, so expect different results from those in the paper.

**Measure it.** Recall is the share of the right passages that search found. Without a labelled set of questions you cannot know whether a change helped. Building that set is often the most valuable hour in a RAG project.

**Cost and time.** Calls: one small call before each search. It adds a short delay to every question.

**Compared with its neighbours.** It is a step that you add in front of RAG, not a replacement for it.

| Term | Meaning |
|---|---|
| Recall at k | Of the passages that should be found, how many are in the top k. |
| Query expansion | Adding words or versions to a query. |
| Hypothetical document | An invented answer, used only as search text. |
| Labelled set | Questions with the known right passages. |

## Case study

**In one line:** 'Talk time vanished' becomes 'prepaid balance deducted', which is the title of the help page.

Telecom customers search the help site in everyday language, while the pages use official terms. Plain search misses most of the five sample questions.

Design decisions in this example:

- The original question is always searched too, so a bad rewrite cannot lose it.
- If the transformation fails, search still runs with the original question.
- A labelled question set measures every strategy, because a transformation can also make search worse.

Common mistakes to avoid:

- Adding a transformation without measuring before and after.
- Replacing the original question instead of adding to it.
- Showing the invented HyDE text to a user as if it were an answer.

## Run it

The [PDF](Query-Transformation.pdf) explains the code line by line.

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
| `query_transformation/offline.py` | Simulated model replies used when there is no API key |
| `query_transformation/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_query_transformation.py` | 5 tests, including failure cases |

## Output in offline mode

```text
Query Transformation: telecom help search  [offline mode]

--- Recall in the top 2 results, 5 labelled questions ---
  none          10%  ###
  rewrite      100%  ##############################
  multi_query  100%  ##############################
  decompose    100%  ##############################
  hyde         100%  ##############################
  (Offline rewrites come from a hand-made dictionary, so these scores only show how to
   measure. Run with --mode live to measure Claude.)

--- can I keep my number if I switch to you ---
  none         ['general#store-visits', 'prepaid#validity-extension']
  rewrite      ['general#store-visits', 'sim#mobile-number-portability']
               searched: can i mobile number portability if i port in
  multi_query  ['sim#mobile-number-portability', 'general#store-visits']
               searched: can i mobile number portability if i port in
               searched: mobile number portability port in
               searched: mobile number portability port in help
  decompose    ['general#store-visits', 'sim#mobile-number-portability']
               searched: can i mobile number portability if i port in
  hyde         ['general#store-visits', 'sim#mobile-number-portability']
               searched: Customers can manage can i mobile number portability if i port in in the app.

Model calls: 24
```

Offline replies come from `query_transformation/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. The table shows the average recall of each strategy next to plain search.
2. Plain search does badly, because the sample questions are full of slang.
3. The offline rewrites come from a hand-made dictionary, so their perfect score is expected. It shows how to measure, not how well Claude does.
4. The second part shows, for one question, which texts were searched and what each strategy found.

## Try it yourself

- Add three questions in your own words to data/evaluation.json and run it in live mode.
- Remove the original question from the list of queries. Which test fails, and why does it matter?

All people, companies, amounts and policies here are fictional.
