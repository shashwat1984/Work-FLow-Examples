# Memory Augmented Workflow

**Context, memory and retrieval workflow patterns** | [Printable PDF](Memory-Augmented-Workflow.pdf) | [All 18 workflows](../README.md)

Keep useful facts from past conversations and bring back the relevant ones when needed.

![Memory Augmented Workflow diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Recall stored facts that relate to the message.
2. Answer using those facts and the recent turns.
3. Extract new lasting facts and save them.
4. Summarise older turns so that the prompt stays small.

## When to use it

- Users come back and should not repeat themselves.
- Conversations are long.
- Preferences change how the answer should look.

## When not to use it

- Each request stands alone.
- You have no consent or legal basis to store personal data.
- The facts already live in a system of record, such as the CRM: read them from there.

## Case study

**In one line:** A telecom assistant remembers the customer's plan, language and planned trip from an earlier chat.

On Monday a customer mentions a plan, a language and a trip to Singapore. On Friday, in a new session, they ask about roaming. The assistant should already know the country.

Design decisions in this example:

- Three memories: recent turns, a running summary and long-term facts in SQLite.
- Code refuses card numbers, PINs and OTPs, even when the model proposes to save them.
- A newer fact replaces the older one, customers are kept apart, and 'forget me' deletes everything.

Common mistakes to avoid:

- Storing whole conversations and calling it memory.
- Never updating or deleting, so old facts give wrong answers.
- Saving the assistant's own guesses as facts about the customer.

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
| `memory_augmented/offline.py` | Simulated model replies used when there is no API key |
| `memory_augmented/store.py` | Long-term memory: one current value per topic, per customer, that can be deleted |
| `memory_augmented/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_memory_augmented.py` | 6 tests, including failure cases |

## Output in offline mode

```text
Memory-Augmented Workflow: telecom assistant  [offline mode]

--- Monday ---
Customer:  Hi, I am on the Infinity 799 plan and I prefer Marathi
Assistant: Thank you, noted.
Customer:  I am travelling to Singapore in January. My card number is 4111 1111 1111 1111
Assistant: Thank you, noted.
Stored for C100: {'language preference': 'Marathi', 'plan': 'Infinity 799', 'travel': 'Singapore'}

--- Friday, new session ---
Customer:  How do I switch on roaming?
Assistant: For Singapore, switch roaming on in the app 24 hours before you fly. Your Infinity 799 plan supports it.
Customer:  Actually I prefer Hindi
Assistant: Thank you, noted.
Customer:  Which language will you use for my bills?
Assistant: We will write to you in Hindi.
Stored for C100: {'language preference': 'Hindi', 'plan': 'Infinity 799', 'travel': 'Singapore'}

--- A different customer ---
Customer:  How do I switch on roaming?
Assistant: Which country are you travelling to?
Stored for C200: {}

Customer asks to be forgotten: 3 facts deleted, 0 left

Model calls: 12
```

Offline replies come from `memory_augmented/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

All people, companies, amounts and policies here are fictional.
