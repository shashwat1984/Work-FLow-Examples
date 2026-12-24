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

## The theory

**Models do not remember.** Each API call starts from nothing. A chat seems to have a memory only because the program sends the earlier messages again. Real memory is therefore something you build: you decide what to store, when to bring it back and when to delete it.

**Three layers.** Recent turns are kept word for word, because the next message often refers to them. Older turns become a summary, because they matter less and cost tokens. Lasting facts go to a database and survive the session. The MemGPT paper compares this with a computer, which moves data between fast memory and disk.

**Extracting facts.** Saving whole conversations is easy, but searching them later is not. This example saves short facts under a topic. A new fact on the same topic replaces the old one, so there is always one current answer.

**Memory is personal data.** Whatever you store can leak, become outdated or be requested by its owner. Good design stores little, keeps customers strictly apart, refuses secrets and offers deletion. Ask your legal team about consent and retention before using this with real customers.

**Cost and time.** Calls: two per message, one to reply and one to extract. A third call summarises when the conversation grows long.

**Compared with its neighbours.** RAG searches documents that are the same for everyone. Memory holds facts about one person that change over time.

| Term | Meaning |
|---|---|
| Short-term memory | The recent turns inside the prompt. |
| Long-term memory | Facts kept in storage between sessions. |
| Upsert | Update the row if it exists, otherwise insert it. |
| Recall | Choosing which stored facts go into the prompt. |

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

The [PDF](Memory-Augmented-Workflow.pdf) explains the code line by line.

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

What happens in this run:

1. Monday: the plan, the language and the trip are stored. The card number is proposed by the simulator on purpose, and it is refused.
2. Friday: a new Conversation object starts with no messages, yet the answer mentions Singapore and the plan.
3. 'Actually I prefer Hindi' replaces Marathi, and the next answer uses Hindi.
4. Customer C200 asks the same question and is asked for the country. Nothing leaked from C100.
5. 'Forget me' deletes three facts, and none are left.

## Try it yourself

- Add a pattern to SENSITIVE that refuses email addresses, and a test that proves it.
- Give each fact an expiry date. A trip should be forgotten sooner than a language.

All people, companies, amounts and policies here are fictional.
