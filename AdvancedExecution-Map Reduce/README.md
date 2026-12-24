# Map Reduce

**Advanced execution and control-flow patterns** | [Printable PDF](Map-Reduce.pdf) | [All 18 workflows](../README.md)

Do the same small task on every document in parallel, then combine the results in stages.

![Map Reduce diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Map: one small call for each document.
2. Group: code sorts the results by key.
3. Reduce: combine each group in batches, then combine the batches.
4. Report: write the final summary from the figures.

## When to use it

- There is far too much text for one prompt.
- Each document can be read on its own.
- You need full coverage, not only the best few matches.

## When not to use it

- The documents fit in one prompt.
- Meaning depends on links between documents.
- You only need the few most relevant documents: use RAG.

## The theory

**An old idea that fits well.** Google described MapReduce in 2004 for processing data on thousands of machines. A map function handles each item alone. A reduce function combines all results that share a key. Because items do not depend on each other, the work can be spread out. The same shape suits model calls, where the limit is not the number of machines but the size of the prompt.

**Full coverage.** RAG reads the few best matches. Map-reduce reads everything. For 'what did customers complain about?' you need everything, because the rare and serious complaint is exactly the one that a search or a sample would miss.

**Reducing in stages.** A thousand issues do not fit in one prompt. So combine them in groups of five, then combine the results in groups of five, and so on. Each round makes the list about five times shorter. The number of rounds grows very slowly, even when the data grows quickly.

**Built for failure.** With a thousand calls, some will fail. A good job retries, continues without the failed item, reports it and can restart without repeating finished work.

**Cost and time.** Calls: one per document, roughly one per five issues, and one report. The map step dominates, so it uses the cheapest model.

**Compared with its neighbours.** Parallelization has a few different jobs. Map-reduce has one job repeated many times, plus grouping.

| Term | Meaning |
|---|---|
| Map | Apply the same function to each item. |
| Shuffle | Group the results by key. Here the key is the theme. |
| Reduce | Combine a group into one result. |
| Checkpoint | Saved progress that a restart can use. |
| Batch size | How many items one reduce call combines. |

## Case study

**In one line:** Complaints are classified one by one, grouped by theme and summarised for management.

The head of cards wants to know what customers complained about this month. Reading a sample misses rare but serious problems, and asking a model to count is unreliable.

Design decisions in this example:

- Counts and averages come from code. The model only classifies and writes.
- A complaint that fails twice is listed in the report, never silently dropped.
- Finished work is saved to a checkpoint, so a restart does not pay for it again.

Common mistakes to avoid:

- Asking the model to count or add up.
- Hiding failed documents, so that totals look complete.
- Using a strong model for the map step, where volume makes it expensive.

## Run it

The [PDF](Map-Reduce.pdf) explains the code line by line.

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
| `map_reduce/offline.py` | Simulated model replies used when there is no API key |
| `map_reduce/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_map_reduce.py` | 6 tests, including failure cases |

## Output in offline mode

```text
Map-Reduce: complaint analysis  [offline mode]

--- 16 complaints processed, 0 failed ---
  billing_error    7  severity 1.9  Customers are charged fees that were waived or already paid.
  app_failure      3  severity 1.3  The app fails at login after the latest update.
  delivery_delay   3  severity 3.0  New cards take far longer to arrive than promised.
  poor_service     2  severity 1.5  Customers repeat their problem to several agents.
  other            1  severity 1.0  No common problem.

The largest theme is billing error with 7 complaints. The most severe is delivery delay, averaging 3.0 of 3. Start here: Customers are charged fees that were waived or already paid.

Calls: map 16, reduce 7, report 1

Model calls: 24
```

Offline replies come from `map_reduce/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. Sixteen map calls classify sixteen complaints.
2. Code groups them: seven billing errors, three app failures, three delivery delays, two about service and one other.
3. Billing has seven issues, which is more than one batch. It needs two calls and a third to combine them. Each other theme needs one.
4. The report names the largest theme and also the most severe one. They are different, which a simple count would hide.

## Try it yourself

- Run python main.py --checkpoint done.jsonl twice. How many map calls does the second run make?
- Set batch_size to 2 and work out the number of reduce calls for billing before you run it.

All people, companies, amounts and policies here are fictional.
