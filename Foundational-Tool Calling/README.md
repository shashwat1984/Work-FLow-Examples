# Tool Calling

**Advanced Agentic AI Workflow Patterns** | [Printable PDF](Tool-Calling.pdf) | [All 18 workflows](../README.md)

The model chooses which of your functions to call. Your code runs them and returns the results.

![Tool Calling diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Describe each tool: name, purpose and typed inputs.
2. The model asks for a tool with specific inputs.
3. Your code checks the inputs and permissions, runs the tool and returns the result.
4. The model asks for another tool or writes the answer.

## When to use it

- The answer needs live data or a real action.
- Exact results matter: balances, dates, calculations.
- Users ask for the same functions in many different words.

## When not to use it

- The model can answer from the text it already has.
- The same function is needed every time: just call it from code.
- An action is dangerous and nobody can confirm or undo it.

## The theory

**The model asks, your code acts.** A language model only produces text. It cannot read a database or block a card. With tool calling, it produces a structured request: a tool name and inputs. Your program decides whether to run it and sends back the result. The model never touches your systems directly.

**The loop.** One question may need several tools. The program repeats: send the conversation, receive a request, run it, add the result, send again. The loop ends when the model answers in plain text. The API keeps no memory between calls, so the whole conversation is sent each time.

**Least privilege.** Give the model the smallest power that does the job. The strongest protection is to make a wrong request impossible to express. No tool here has a customer ID input, so no clever message can make the model ask for another customer's data.

**Reading and changing are different.** A wrong read wastes a second. A wrong change blocks somebody's card. Actions with effects need a confirmation that comes from outside the conversation.

**Cost and time.** Calls: one per turn of the loop, usually two or three. Each turn sends the whole conversation again.

**Compared with its neighbours.** ReAct also acts step by step, but writes down a reason for each step. RAG is a search that always runs first.

| Term | Meaning |
|---|---|
| Tool definition | Name, description and input schema, sent to the model with each request. |
| tool_use / tool_result | The two message parts that carry a request and its answer. An ID connects them. |
| Session | What your app knows about the signed-in user. The model does not control it. |
| Idempotent | Safe to repeat: doing it twice has the same effect as once. |

## Case study

**In one line:** A card assistant looks up a balance or blocks a lost card through the bank's own functions.

Customers ask about balances and transactions, or need to block a lost card. The assistant must use real data, must never reach another customer's data, and must not block a card by misunderstanding.

Design decisions in this example:

- The customer ID comes from the login session. No tool accepts one, so the model cannot ask for another customer.
- Blocking a card needs a confirmation that only the app can set, not a sentence in the chat.
- Bad inputs return an error that the model can read and correct.

Common mistakes to avoid:

- Putting the user's identity in the tool inputs, where a prompt can change it.
- Vague tool descriptions, which lead to the wrong tool.
- Having no limit on the number of turns.

## Run it

The [PDF](Tool-Calling.pdf) explains the code line by line.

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
| `tool_calling/bank.py` | A small in-memory card system. In production this is your API gateway |
| `tool_calling/offline.py` | Simulated model replies used when there is no API key |
| `tool_calling/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_tool_calling.py` | 5 tests, including failure cases |

## Output in offline mode

```text
Tool Calling: card servicing assistant  [offline mode]

--- How much do I owe? ---
  tool list_cards({})
  tool get_balance({'card_last4': '4417'})
You owe INR 18,250.50 on card 4417, due 2027-01-05.

--- Show my big transactions ---
  tool list_cards({})
  tool list_transactions({'card_last4': '4417', 'minimum_amount_inr': 1000})
Transactions of INR 1,000 or more: 2026-12-14 IndiRail INR 2,140; 2026-12-18 HomeKart Online INR 7,499.

--- What is the balance on card 9023? ---
  tool list_cards({})
  tool get_balance({'card_last4': '9023'}) ERROR
I cannot find a card ending 9023 on your profile. Please check the number.

--- I lost my card, block it ---
  tool list_cards({})
  tool block_card({'card_last4': '4417'})
Card 4417 stops working at once and is replaced. Please confirm in the app if you want me to go ahead.

--- I lost my card, block it [confirmed in app] ---
  tool list_cards({})
  tool block_card({'card_last4': '4417'})
Card 4417 is now blocked.

Model calls: 15
```

Offline replies come from `tool_calling/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. 'How much do I owe?': the model lists the cards, then asks for the balance. The amount comes from the data, not from the model.
2. 'Balance on card 9023': that card exists but belongs to another customer. The tool reports an error and reveals nothing.
3. 'I lost my card, block it': the tool answers confirmation_required, and the card stays active.
4. The same request with a confirmation from the app blocks the card.

## Try it yourself

- Add a tool that returns reward points. You need data, a function and one registry.add line.
- Find the test that proves no tool accepts a customer ID. Add such an input and watch the test fail.

All people, companies, amounts and policies here are fictional.
