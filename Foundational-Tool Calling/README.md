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

All people, companies, amounts and policies here are fictional.
