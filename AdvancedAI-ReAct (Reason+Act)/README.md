# ReAct (Reason+Act)

**Advanced Agentic AI Workflow Patterns** | [Printable PDF](ReAct-Reason-Act.pdf) | [All 18 workflows](../README.md)

The model gives a short reason, takes one action, observes the result, and repeats until it can conclude.

![ReAct (Reason+Act) diagram](diagram.png)

*Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output.*

## How it works

1. Reason: say what the evidence shows and what to check next.
2. Act: run exactly one tool.
3. Observe: add the result to the trail.
4. Repeat, or finish when the evidence supports a conclusion.

## When to use it

- Each step depends on what the last step found.
- You need a readable trail of why each step was taken.
- The path cannot be drawn in advance, as in diagnosis or investigation.

## When not to use it

- The steps are known: use Prompt Chaining.
- One lookup is enough: use Tool Calling.
- Actions change real systems and there is no approval step.

## Case study

**In one line:** A network agent checks alarms, then a link, then recent changes, and finds the cause of an outage.

Customers near a mobile site have no data. An engineer would follow the evidence from one system to the next. The two sample faults look alike but need different paths.

Design decisions in this example:

- All tools are read-only, so a wrong step costs time and not service.
- The agent cannot conclude before it has at least one observation.
- The loop stops on a repeated action or after eight steps, and says so.

Common mistakes to avoid:

- Letting the agent take several actions at once, which makes the trail hard to follow.
- Accepting a conclusion that no observation supports.
- Having no protection against going round in circles.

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
| `react_agent/models.py` | Typed data passed between steps |
| `react_agent/network.py` | Read-only network diagnostics. In production these call your NMS and ticketing APIs |
| `react_agent/offline.py` | Simulated model replies used when there is no API key |
| `react_agent/workflow.py` | The workflow itself: start reading here |
| `data/` | Fictional sample data |
| `tests/test_react_agent.py` | 4 tests, including failure cases |

## Output in offline mode

```text
ReAct: network fault diagnosis  [offline mode]

--- Customers near SITE-204 have no mobile data since 14:05 ---
1. Reason: Start with the alarms at the affected site.
   Act: check_alarms(SITE-204)
   Observe: Radio healthy. Backhaul LINK-88 DOWN since 14:04
2. Reason: The site is up but LINK-88 is reported down, so check the link.
   Act: check_link(LINK-88)
   Observe: Port down at the hub end, optical level normal
3. Reason: The link failed suddenly. A recent change may explain it.
   Act: recent_changes(LINK-88)
   Observe: CHG-5521 at 14:03: hub port profile updated
Root cause: LINK-88 was taken down by CHG-5521 at 14:03: hub port profile updated

--- SITE-311 is completely down since 03:40 ---
1. Reason: Start with the alarms at the affected site.
   Act: check_alarms(SITE-311)
   Observe: Site unreachable, no telemetry since 03:40
2. Reason: The site itself is not answering, so check its power.
   Act: check_power(SITE-311)
   Observe: Mains failed 01:10, battery empty at 03:39
Root cause: SITE-311: Mains failed 01:10, battery empty at 03:39

Model calls: 7
```

Offline replies come from `react_agent/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

All people, companies, amounts and policies here are fictional.
