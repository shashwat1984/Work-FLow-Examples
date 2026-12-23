# Multi Agent Collaboration

**Advanced Agentic AI Workflow Patterns** | [Printable PDF](Multi-Agent-Collaboration.pdf) | [All 18 workflows](../README.md)

Several equal specialists discuss a problem on a shared board and work toward agreement.

![Multi Agent Collaboration diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Give each agent a clear role and its own interest to protect.
2. All agents post their position at the same time.
3. In the next round, each reads the others' points and may move.
4. Code checks for agreement. If there is none, a person decides.

## When to use it

- The decision has real trade-offs between different interests.
- Seeing the disagreement is useful in itself.
- One prompt playing every role gives one-sided answers.

## When not to use it

- One agent with a good prompt gives the same quality.
- There is one correct answer that can be looked up.
- Cost matters: three agents and three rounds make nine calls.

## Case study

**In one line:** Risk, customer value and compliance agents discuss a credit limit request until they agree or escalate.

A customer asks for a higher credit limit. Risk wants to avoid losses, the customer team wants to help, and compliance must follow the rules. The output is a recommendation for a credit officer, not a final decision.

Design decisions in this example:

- Agents post at the same time, so nobody gains from speaking last.
- Compliance has a veto for rule breaches. The others cannot outvote it.
- After three rounds without agreement, the officer gets the full discussion.

Common mistakes to avoid:

- Agents that agree too quickly because the prompt rewards harmony.
- Having no rule for ending the discussion.
- Letting a majority vote override a legal requirement.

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
| `multi_agent/models.py` | Typed data passed between steps |
| `multi_agent/offline.py` | Simulated model replies used when there is no API key |
| `multi_agent/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_multi_agent.py` | 4 tests, including failure cases |

## Output in offline mode

```text
Multi-Agent Collaboration: credit limit panel  [offline mode]

--- CLI-1: agreed at INR 300,000 after 2 round(s) ---
  R1 risk       approve  INR 250,000  0 missed payments in 12 months supports this much.
  R1 customer   approve  INR 350,000  Uses 62% of the limit and pays on time.
  R1 compliance approve  INR 400,000  Income proof is verified and the amount is inside the policy cap.
  R2 risk       approve  INR 300,000  The spend history is good evidence, so I can move up.
  R2 customer   approve  INR 300,000  A step up now and a review in six months is fair.
  R2 compliance approve  INR 300,000  Income proof is verified and the amount is inside the policy cap.
Note: All three agents support this limit

--- CLI-2: vetoed after 1 round(s) ---
  R1 risk       approve  INR 220,000  0 missed payments in 12 months supports this much.
  R1 customer   approve  INR 500,000  Uses 40% of the limit and pays on time.
  R1 compliance reject   INR       0  Income proof is not verified, so policy does not allow an increase.
Note: Income proof is not verified, so policy does not allow an increase.

--- CLI-3: escalated after 3 round(s) ---
  R1 risk       reject   INR  40,000  3 missed payments in 12 months supports this much.
  R1 customer   approve  INR 300,000  Uses 95% of the limit and pays on time.
  R1 compliance approve  INR 320,000  Income proof is verified and the amount is inside the policy cap.
  R2 risk       reject   INR  40,000  Recent missed payments mean I cannot support an increase.
  R2 customer   approve  INR 300,000  The customer's income still supports the request.
  R2 compliance approve  INR 170,000  Income proof is verified and the amount is inside the policy cap.
  R3 risk       reject   INR  40,000  Recent missed payments mean I cannot support an increase.
  R3 customer   approve  INR 300,000  The customer's income still supports the request.
  R3 compliance approve  INR 170,000  Income proof is verified and the amount is inside the policy cap.
Note: No agreement: a credit officer should decide

Model calls: 18
```

Offline replies come from `multi_agent/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

All people, companies, amounts and policies here are fictional.
