# State Machine/ Graph Workflow

**Advanced execution and control-flow patterns** | [Printable PDF](State-Machine-Graph-Workflow.pdf) | [All 18 workflows](../README.md)

Draw the process as steps and allowed moves. Progress is saved, so it can pause, loop and resume.

![State Machine/ Graph Workflow diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Define each step as a node that reads and updates a shared state.
2. Declare which moves are allowed from each node.
3. Let the model work inside nodes. Let code choose the next node.
4. Save the state after every node, so that a run can stop and continue.

## When to use it

- The process has branches, loops and waiting times.
- It runs for hours or days and must survive a restart.
- Auditors need to see exactly which path was taken.

## When not to use it

- The steps are a straight line: use Prompt Chaining.
- The path is truly open: use ReAct.
- The task ends in one request and never waits.

## The theory

**States and transitions.** A state machine describes a process by where it can be and how it may move. Payment and order systems have worked this way for decades, because the question 'can this happen now?' always has a clear answer.

**Where the model fits.** The model reads a statement or judges evidence inside a node. It does not choose the next node. Code reads the structured answer and applies the rule. You get the model's understanding of language and the predictability of a fixed process.

**Durable execution.** The state is saved after every node. If the program stops, the next run loads the state and continues from the same place. The node that was interrupted runs again, so nodes that pay or send something must be safe to repeat.

**Loops with a limit.** A graph can go back, which a chain cannot. Asking for better evidence is a loop. The state counts the requests, and after two the case goes to a person.

**Cost and time.** Calls: only in nodes that use a model. This process of several weeks needs three.

**Compared with its neighbours.** A chain is a graph with one straight line. ReAct is a graph where the model draws the edges. Libraries such as LangGraph offer the same ideas with more features.

| Term | Meaning |
|---|---|
| Node | One step. It receives the state and returns changes to it. |
| Edge | An allowed move from one node to another. |
| Conditional edge | Several possible moves, with a function that chooses. |
| Checkpoint | The saved state and the name of the next node. |
| Interrupt | A planned pause for something from outside. |

## Case study

**In one line:** A dispute moves through triage, evidence, assessment and chargeback over several weeks.

A card dispute can wait days for evidence, loop when the evidence is weak, and take a different branch for fraud. A crash in the middle must not start it again or lose a document.

Design decisions in this example:

- Every possible move is declared. Any other move raises an error.
- The state is saved after each node. A crash repeats one node at most.
- The diagram can be printed from the code, so it cannot go out of date.

Common mistakes to avoid:

- Letting the model name the next step freely.
- Having no limit on loops.
- Making a step that pays or sends something unsafe to repeat after a crash.

## Run it

The [PDF](State-Machine-Graph-Workflow.pdf) explains the code line by line.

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
| `state_graph/engine.py` | A small graph engine: nodes, conditional edges, checkpoints, pause and resume |
| `state_graph/offline.py` | Simulated model replies used when there is no API key |
| `state_graph/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_state_graph.py` | 6 tests, including failure cases |

## Output in offline mode

```text
State Machine: dispute lifecycle  [offline mode]

--- Customer opens the dispute ---
Status: waiting: customer evidence
Path so far: triage -> request_evidence

--- Two days later: a screenshot arrives ---
Status: waiting: customer evidence
Path so far: triage -> request_evidence -> wait_for_evidence -> assess -> request_evidence
Assessment: weak. A screenshot alone does not prove non-delivery.

--- A week later: better evidence arrives ---
Status: completed
Path so far: triage -> request_evidence -> wait_for_evidence -> assess -> request_evidence -> wait_for_evidence -> assess -> raise_chargeback
Assessment: strong. The document settles the claim.
Outcome: chargeback raised

Model calls: 3
```

Offline replies come from `state_graph/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

1. The dispute opens. Triage says 'not received', evidence is requested, and the run pauses. The program could end here.
2. Two days later a screenshot arrives. The run continues at the waiting node and does not repeat triage.
3. The screenshot is weak evidence, so the graph loops back and asks again.
4. The merchant's email settles it. The path shows every step, and a chargeback is raised.

## Try it yourself

- Run python main.py --diagram and paste the result into mermaid.live to see the graph.
- Add a node that tells the customer the outcome before END. Which two lines change?

All people, companies, amounts and policies here are fictional.
