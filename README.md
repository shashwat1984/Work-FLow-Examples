# Agentic AI Workflow Examples

18 agentic AI workflows, each as a small, tested Python program built around a banking or telecom case study.

**[Read the full guide (PDF)](docs/Agentic-AI-Workflow-Patterns-Guide.pdf)**: the theory behind every workflow, the code explained line by line, and the complete comparison table.

## Quick start

You need Python 3.11 or newer.

```bash
git clone https://github.com/shashwat1984/Work-FLow-Examples.git
cd Work-FLow-Examples
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # macOS or Linux
pip install -e ".[dev]"

python run_all.py                 # run all 18 examples
pytest                            # run all tests
```

No API key is needed for this. Without a key, each example uses simulated model replies.

## Connect to Claude

1. Create an API key at <https://platform.claude.com>. API usage is billed separately from a Claude app plan.
2. Copy `.env.example` to `.env`.
3. Put the key after `ANTHROPIC_API_KEY=` in `.env`.
4. Run any example with `python main.py --mode live`. The estimated cost is printed at the end.

`.env` is in `.gitignore`. Never commit a key, and never paste one into a chat or an issue.

Models are set in `.env`, not in code:

| Tier | Default | Used for |
|---|---|---|
| fast | `claude-haiku-5-5` | classification, extraction, high volume |
| balanced | `claude-sonnet-5-6` | most writing and tool use |
| deep | `claude-opus-5-6` | planning, judging, diagnosis |

## The workflows

### Foundational Agentic AI Workflow Patterns

| Workflow | Idea | Case study |
|---|---|---|
| [Prompt Chaining](Foundational-Prompt%20Chaining/) | Split one big task into fixed steps. Each step's output feeds the next, with checks in between. | A bank extracts the facts from a dispute, checks them against its ledger, then drafts the reply letter. |
| [Routing](Foundational-Routing/) | Classify the input once, then send it to the specialist prompt, model or team built for it. | A telecom help desk sends bill questions, network faults and fraud reports to three different handlers. |
| [Parallelization](Foundational-Parallelization/) | Run independent model calls at the same time, then join the results with code. | Four reviewers check a new merchant's identity, finances, website and delivery at the same time. |
| [Orchestrator-Worker](Foundational-Orchestrator-Worker/) | One model studies the request, decides the subtasks, gives them to workers and combines the results. | A lead architect agent decides which specialists must assess a change to a payments platform. |
| [Evaluator-Optimizer](Foundational-Evaluator-Optimizer/) | One call writes, a second call judges against clear criteria, and the loop repeats until it passes. | An outage SMS is rewritten until it is clear, polite, under 300 characters and has the fix time. |

### Advanced Agentic AI Workflow Patterns

| Workflow | Idea | Case study |
|---|---|---|
| [Tool Calling](Foundational-Tool%20Calling/) | The model chooses which of your functions to call. Your code runs them and returns the results. | A card assistant looks up a balance or blocks a lost card through the bank's own functions. |
| [ReAct (Reason+Act)](AdvancedAI-ReAct%20%28Reason%2BAct%29/) | The model gives a short reason, takes one action, observes the result, and repeats until it can conclude. | A network agent checks alarms, then a link, then recent changes, and finds the cause of an outage. |
| [Reflection/Self-Correction](AdvancedAI-Reflection-Self-Correction/) | The model tests its own work against real feedback, finds what is wrong and fixes it. | An analyst agent writes SQL, reads the database error, fixes it, then notices that refunds were counted. |
| [Multi Agent Collaboration](AdvancedAI-Multi%20Agent%20Collaboration/) | Several equal specialists discuss a problem on a shared board and work toward agreement. | Risk, customer value and compliance agents discuss a credit limit request until they agree or escalate. |
| [Hierarchical Agent Workflow](AdvancedAI-Hierarchical%20Agent%20Workflow/) | Manager agents split work downward level by level, and short summaries travel back up. | A programme director agent plans a billing migration through three leads and five specialists. |
| [Human In the Loop](AdvancedAI-Human%20In%20the%20Loop/) | The agent prepares the action. A person approves, changes or rejects it before it happens. | Small goodwill credits are paid automatically. Larger ones wait for a supervisor. |

### Context, memory and retrieval workflow patterns

| Workflow | Idea | Case study |
|---|---|---|
| [RAG Workflow](CMR-RAG%20Workflow/) | Find the most relevant passages first, then answer using only those passages, with sources. | A customer asks about overseas card charges and gets the answer with the policy section it came from. |
| [Agentic RAG](CMR-Agentic%20RAG/) | The model decides where to search, judges what it found, and searches again until it has enough. | 'Can I use the lounge for free?' needs the customer's card, the lounge rule and last quarter's spend. |
| [Query Transformation](CMR-Query%20Transformation/) | Improve the question before searching, so that search can find what the user means. | 'Talk time vanished' becomes 'prepaid balance deducted', which is the title of the help page. |
| [Memory Augmented Workflow](CMR-Memory%20Augmented%20Workflow/) | Keep useful facts from past conversations and bring back the relevant ones when needed. | A telecom assistant remembers the customer's plan, language and planned trip from an earlier chat. |
| [Semantic Caching](CMR-Semantic%20Caching/) | Save answers and reuse them when a new question means the same thing. | 'Price of the 799 plan?' reuses the answer to 'What is the cost of the 799 plan?' |

### Advanced execution and control-flow patterns

| Workflow | Idea | Case study |
|---|---|---|
| [Map Reduce](AdvancedExecution-Map%20Reduce/) | Do the same small task on every document in parallel, then combine the results in stages. | Complaints are classified one by one, grouped by theme and summarised for management. |
| [State Machine/ Graph Workflow](AdvancedExecution-State%20Machine-Graph%20Workflow/) | Draw the process as steps and allowed moves. Progress is saved, so it can pause, loop and resume. | A dispute moves through triage, evidence, assessment and chargeback over several weeks. |

## How the code is organised

```text
shared/agentkit/        client, tools, search, tracing and settings used by every example
<workflow>/main.py      run this
<workflow>/<package>/   the workflow: workflow.py, models.py, offline.py
<workflow>/data/        fictional sample data
<workflow>/tests/       tests, including failure cases
docs/                   the PDF guide and the script that builds all documentation
run_all.py              run every example
```

Every example follows the same rules:

- **The workflow depends on an interface, not on an SDK.** `LLMClient` has a live and an offline version.
- **Model output is checked before use.** Structured replies are validated with Pydantic.
- **Code does what code is good at:** limits, arithmetic, permissions and policy.
- **User text is data.** It is escaped and wrapped in tags. This lowers the risk of prompt injection but does
  not remove it, so important limits are also enforced in code.
- **Every loop has a limit,** and every failure has a defined result.

## What to add before production

These are teaching examples with production habits, not a finished product. A real deployment also needs
sign-in and access control, a managed database, monitoring, evaluation on your own data, a real embedding model
for the search examples, and a privacy and security review.

## Docker

```bash
docker build -t workflow-examples .
docker run --rm workflow-examples "Foundational-Routing"
```

## Rebuild the documentation

Install Graphviz, then run `pip install -e ".[docs]"` and `python docs/build_docs.py`.

## License

Released under the [MIT License](LICENSE).
