# Agent Readiness specs

One folder for each `CS-AGENT-nnn` check of `clrsig agent-readiness` (experimental): `faulty.yaml` is a small OpenAPI spec that raises the check, `fixed.yaml` is the same spec with the problem fixed. Both are otherwise clean, so a faulty spec raises its own check and nothing else.

These are descriptions of an API only: there is no server to run and nothing is sent. They show how well an API is described for AI agents, not that a server behaves as described.

```sh
./check.sh /path/to/clrsig
```

The pages at https://clrsig.com/agent-readiness/rules/ show the same problems as short fragments.

## Phase 0 probe kit (`probe/`)

A hand-run experiment in a chat screen, for the question whether a language model does worse on a badly described spec: prompts to paste, files to upload, a scorer and a stop rule. See `probe/README.md`. No key, no API, nothing sent from this repository.

