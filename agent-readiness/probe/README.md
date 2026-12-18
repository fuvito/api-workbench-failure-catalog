# Phase 0: does a model do worse on a badly described spec?

A small experiment, run by hand in a chat screen. **No key, no API, nothing installed, nothing sent from this repository.** It belongs to the proposal `docs/enhancements/2026-12-18-agent-readiness-llm-probe.md` in `api-workbench`, which says: prove the idea adds signal before building anything. This is only that proof, and nothing in `clrsig` changes.

## The question

`clrsig agent-readiness` finds problems with rules. Does a language model, shown the same spec as a tool list, actually behave worse on a badly described spec than on a well described one? If it does not, an LLM probe would add nothing, and we stop.

## What is here

One realistic spec, a ticket service with **14 operations**, in **eight variants**. The tasks are 14 plain requests that never contain a tool name ("Show me the tickets that are waiting for the customer to reply, just the first five."), one per operation, with a pair or two that are easy to confuse (list or search, close one or close many).

| Prompt | Variant | What is degraded |
|---|---|---|
| `p1` | GOOD | nothing: the control |
| `p2` | POOR | everything below, at once |
| `p3` | NAMES | the operation names are words that say nothing (`process`, `execute`, `handle`...) |
| `p4` | SUMMARY | no summaries |
| `p5` | DESC | no descriptions |
| `p6` | PARAMS | parameters and fields have no description and no type |
| `p7` | BODY | request bodies are free-form objects |
| `p8` | EFFECT | delete and bulk close do not say what they do |

The data is made up: it is safe to paste anywhere.

```
kit/prompts/p1.txt ... p8.txt   the whole message to paste into a chat (tools and tasks included)
kit/upload/p1-tools.json ...    the tool list as a file, for a chat that takes uploads
kit/upload/prompt-for-upload.txt   the short message to paste together with an uploaded tools file
kit/specs/                      the same variants as OpenAPI specs, for the cross-check
kit/key.json                    the answers (which tool each task needs); the scorer reads it, you do not need to
build.py  score.py  crosscheck.sh
```

Rebuild the kit with `python3 build.py` (python 3, no packages). The same script gives the same files.

## How to run it

**Use a fresh chat for every prompt.** Turn off web search, tools, memory and custom instructions if the screen has them. Note the exact model name shown on the screen.

1. Open a new chat in a model (Gemini, ChatGPT, Claude, a local one in a chat window).
2. Paste the whole of `kit/prompts/p1.txt` and send it. (Or: upload `kit/upload/p1-tools.json` and paste `kit/upload/prompt-for-upload.txt`.)
3. Copy the reply and save it, as it is, to `answers/<model>__p1__1.txt`, for example `answers/gemini-2.5-pro__p1__1.txt`. The last number is the trial. Do not fix or edit the reply, even when it is wrong.
4. New chat, next prompt.
5. Score: `python3 score.py answers/`. Save the output to `results/summary.md` with the date.

**Round 1 (the first question, about 20 minutes per model):** `p1`, `p2`, `p3` and `p6`, one trial each, in two or three models. Look at GOOD against POOR.

**Round 2 (only if round 1 shows a gap):** repeat round 1 as trial 2, then run `p4`, `p5`, `p7` and `p8`. Chat screens do not let you set the temperature, so a second trial is how you see whether the result is stable.

**Cross-check (optional, one minute):** `./crosscheck.sh /path/to/clrsig` lists the checks that each variant raises. Each variant raises the checks it was built for (NAMES: 001, SUMMARY: 002, DESC: 003 and 017, PARAMS: 004, 005, 007 and 008, BODY: 006, EFFECT: 017). Every variant, GOOD included, also raises two background notes, 020 (the bulk close) and 021 (POST without idempotency information), so those two do not tell the variants apart.

## The same pair from the sandbox

`api-workbench-sandbox` serves the good and the poor ticket spec too, at `/agent-ready/openapi.yaml` and `/agent-poor/openapi.yaml` (spec only: no operation is implemented). The sandbox's poor spec has one extra deliberate defect, a `GET` that declares a request body (CS-AGENT-016), so it exits 1 at the default `--fail-on`. It is not the probe's `p2-poor.json`, which stays unchanged for the experiment.

## See one fail and one pass from a local server (optional)

`clrsig agent-readiness` can read a spec from an address. Serve the variants and point it at two of them:

```sh
cd kit/specs && python3 -m http.server 8765        # leave it running; stop it with Ctrl+C
```

In another terminal:

```sh
clrsig agent-readiness http://127.0.0.1:8765/p1-good.json --fail-on warning   # ready as far as a spec can show, exit 0
clrsig agent-readiness http://127.0.0.1:8765/p2-poor.json --fail-on warning   # needs work, 50 warnings, exit 1
```

(Checked with clrsig v0.29.0.) `--fail-on warning` is needed for the poor spec to fail: it has warnings and no failure-level finding, so with the default (`--fail-on failure`) it exits 0 and only the verdict says "needs work". Nothing is sent to the served files' host other than the request for the file, and no API is behind it.

A permanent version of this in the sandbox (`/agent-ready/` and `/agent-poor/` next to the three families) is **not** built: it would change the sandbox's "three families" rule, need its own expectations and tests, move the clrsig pin from 0.28.6 to 0.29.0 or later, and need a new Docker image. See the options in the engineering changelog entry of 2026-12-18.

## How to read the result

`score.py` prints, per model and variant: **tool right** (did it choose the operation the task was written for), **args valid** and **args exact** (when the tool was right: do the arguments satisfy the schema of the good spec, and carry the values the task asked for), and **confirm recall** (did it ask a person to confirm the delete and the bulk close).

| Result | Meaning |
|---|---|
| GOOD beats POOR by **15 points or more** in tool right, in at least two models, and the trials agree within about 10 points | **Signal.** The idea is worth the next step. Look at which single variants carry the gap (that says which checks matter to a model). |
| The gap is **under 10 points** in every model | **Stop.** A model copes with a badly described spec at this size, and an LLM probe would add nothing. Record it as a decision and do not build. |
| Between, or the trials disagree | **Inconclusive.** Run round 2, or make the test harder (more tools). Do not read it as a yes. |

Two things can fool you:
- **A ceiling:** strong models may score close to 100% on both GOOD and POOR with only 14 tools, which would read as "no signal" because the test was too easy, not because the idea is wrong. If that happens, say so in the result and decide whether to try a larger tool list (for example 40 operations). That is a deliberate choice, not a default.
- **A small sample:** 14 tasks per run. A few points is noise. Treat gaps of 10 to 15 points as inconclusive.

## What this does not test

Only the checks a model's behaviour can show here: `CS-AGENT-001` to `008` (names, summaries, descriptions, parameters, free-form bodies, the limit and the identifiers, through the tool it picks and the arguments it builds) and `017` (through the confirm question). It does not test the errors (012), dates in a response (013), paging of a list (014), security (015), method and status (016), addresses (018), files (019), bulk (020), idempotency (021) or the 202 outcome (022). Two more are not exercised because the spec avoids them: 009 (deep nesting), 010 (operations that look alike) and 011 (the path names its parameters). It cannot say that a model is "ready" or "not ready": it observes one model, one day, one prompt.

## Limits to keep in mind

- A chat screen is not an adapter: the model sees the tools as text in the message, not as native tool definitions, so it can behave differently from a real tool-calling setup.
- The model and the chat product change without notice. Record the model name and the date with every result.
- The same model may have seen these specs if you paste them often. The data is made up, but the pattern is common.

## Record the result

Add a dated row to the decision log of `api-workbench/docs/enhancements/2026-12-18-agent-readiness-llm-probe.md` with the models, the gap and the decision (signal, stop or inconclusive), and keep `answers/` and `results/` in this repository so the result can be checked.
