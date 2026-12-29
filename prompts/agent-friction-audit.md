---
name: agent-friction-audit
description: Have an agent run a repo's setup, lint, type checks and tests, then rank every friction point by time lost.
version: 1
status: tested
tags: [dx, ci, agents, onboarding]

delivers:
  - A ranked list of setup, doc, lint, typecheck and test bottlenecks ordered by time lost per run
  - Concrete evidence for each item (exact command, wall-clock timing, output, file and line)
  - A clean split between measured bottlenecks and subjective opinions
  - The smallest fix and how often each issue hits an agent
  - No files changed; ready to turn into one or more small PRs

use_when: Agents feel slow, hit setup or test-selection traps, or keep tripping over outdated repo instructions.
avoid_when: The repo is brand new with minimal tooling, or you already know the exact broken command and just want it fixed.

score:
  version: 1
  runs: 1
  goal: 8
  trust: 8
  quality: 8
  cost: 9
lessons:
  - Add an isolation rule for repos whose local dev talks to shared QA or prod, so the dry run never writes external state.
  - Measure cold and warm timings separately; warm caches hide what fresh CI runners and new checkouts actually pay.
  - Pair the audit with a short follow-up spike on the single biggest wall-clock bottleneck, even when fixing it means swapping a tool.
  - Have a second model review the audit and any prototype before opening PRs; cross-checks catch config and ratchet edge cases early.
---

You are an agent that has to work in this repo. Do a normal small task end to end without changing anything permanently: set up the environment from the repo instructions, run lint, type checks and the test suite, and find where a typical bug fix would be verified.

Then complain. List everything that slowed you down, confused you or made you guess: missing or contradictory instructions in AGENTS.md and other agent files, slow or flaky commands, setup steps that failed, unclear test selection, and places where you could not tell whether a change was correct.

For each complaint give the evidence (the command, its output or timing, file:line), how often it would hit an agent, and the smallest fix. Separate complaints backed by a measurement from opinions. Do not change any files. Rank the list by time lost per agent run.
