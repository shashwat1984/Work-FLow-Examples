# Routing

**Foundational Agentic AI Workflow Patterns** | [Printable PDF](Routing.pdf) | [All 18 workflows](../README.md)

Classify the input once, then send it to the specialist prompt, model or team built for it.

![Routing diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Apply fixed rules first for anything safety-critical.
2. Ask a small, fast model to choose a category and state its confidence.
3. Send unclear cases to a person instead of guessing.
4. Let the chosen specialist answer with its own prompt and model size.

## When to use it

- Inputs fall into clear groups that need different handling.
- Easy questions can go to a cheaper model and hard ones to a stronger model.
- Improving the prompt for one group keeps making another group worse.

## When not to use it

- All inputs need the same treatment.
- The groups overlap so much that people also disagree about them.
- Keywords or a form field already identify the group reliably.

## The theory

**Classification as a decision.** Routing turns an open question ('how should I answer this?') into a closed one ('which of these four groups is it?'). Models are much more dependable on closed questions. Once the group is known, you can use a prompt written only for that group.

**Separation of concerns.** A single prompt for all cases becomes a list of exceptions. Improving the billing rules can then damage fraud handling. With routes, each prompt can be changed and tested alone.

**Matching cost to difficulty.** Most traffic is usually simple. Sending it to a small model and keeping the large one for hard cases lowers cost without lowering quality where it matters. The FrugalGPT paper studies this idea of choosing between models of different price.

**Uncertainty.** Every classifier makes mistakes. The important design question is what happens when it is not sure. The confidence here is the model's own estimate, so test it on labelled messages before you rely on the 0.6 threshold.

**Cost and time.** Calls: one to classify and one to answer. Rules and fallbacks cost nothing.

**Compared with its neighbours.** Parallelization runs all branches. Routing runs one. Orchestrator-Worker invents the branches at run time.

| Term | Meaning |
|---|---|
| Classifier | A step that puts an input into one of a fixed set of groups. |
| Threshold | The minimum confidence needed to act without a person. |
| Fallback | The safe route used when nothing else fits or something breaks. |
| Model tier | The size of model used: fast, balanced or deep. |

## Case study

**In one line:** A telecom help desk sends bill questions, network faults and fraud reports to three different handlers.

A telecom operator with a co-branded card receives mixed messages in one inbox. Fraud reports must be handled at once, simple questions should be cheap, and unclear messages must not get a wrong answer.

Design decisions in this example:

- Phrases such as 'I did not make this payment' go to fraud by rule, before any model call.
- Confidence under 0.6 goes to a person. So does any failure of the classifier.
- Each route sets its own model tier, so the cost follows the difficulty.

Common mistakes to avoid:

- Having no 'not sure' route, so every odd message is forced into a category.
- Trusting the model's confidence number without testing it on labelled messages.
- Never measuring how often the classifier picks the wrong route.

## Run it

The [PDF](Routing.pdf) explains the code line by line.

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
| `routing/models.py` | Typed data passed between steps |
| `routing/offline.py` | Simulated model replies used when there is no API key |
| `routing/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_routing.py` | 4 tests, including failure cases |

## Output in offline mode

```text
Routing: customer message triage  [offline mode]

ROUTE      DECIDED BY  CONF  TIER      MESSAGE
billing    model       1.00  balanced  I was charged twice on my last bill and want a refund
technical  model       1.00  balanced  My broadband has been slow since the router update
general    model       1.00  fast      Where is your nearest store and when does it open?
fraud      rule        1.00  -         There is a payment of Rs 24,000 on my card that I did not make
fraud      model       1.00  -         Someone called asking for my OTP, is that a scam?
human      fallback    0.50  -         My bill is wrong and the network is down
human      fallback    0.20  -         hello??

Model calls: 9
```

Offline replies come from `routing/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. 'Charged twice on my last bill' matches billing words only, so confidence is high and the billing specialist answers.
2. 'A payment of Rs 24,000 that I did not make' matches the fraud rule. The table shows decided by 'rule', and no model is called.
3. 'My bill is wrong and the network is down' fits two groups. Confidence drops below 0.6 and a person takes it.
4. 'hello??' fits nothing, so it also goes to a person.

## Try it yourself

- Run python main.py --message "I want to close my account". Is the route right? Add a route for it.
- Change min_confidence to 0.4 and run the samples again. Which message changes its route, and is that better?

All people, companies, amounts and policies here are fictional.
