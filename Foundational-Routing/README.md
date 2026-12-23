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

All people, companies, amounts and policies here are fictional.
