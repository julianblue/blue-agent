---
name: regression-guardrails
description: Study a repo's past bugs and add cheap CI checks that would have stopped them.
version: 1
status: tested
tags: [ci, code-quality, agents]

inputs:
  repo: Repository to study
  main_branch: Branch that counts as current
  issue_source: Issue tracker or labels that hold closed bugs
  checks_folder: Folder with the checks that already exist
  off_limits: Files the agent must not touch

delivers:
  - A list of past bugs with their causes, and which check covers each one
  - Lint rules, stricter types and small custom checks, wired into CI
  - Coverage before and after, counting only proven checks
  - Often, bugs that are still live, found by the new checks
  - A local branch; nothing is pushed

use_when: The repo has a long fix history and working CI, and its bugs repeat in shape.
avoid_when: The repo is young, or most bugs are wrong business rules, model behaviour or outside services.

score:
  version: 1
  runs: 1
  goal: 3
  trust: 9
  quality: 7
  cost: 3
lessons:
  - Treat 90% as a direction. Stop when new checks become noisy, and report the honest number.
  - Work in a separate git worktree, so the user's own checkout is never touched.
  - Freeze the list of past bugs before writing any check, so the total can't shift.
  - Before calling a bug uncatchable, write a trial check and run it. Otherwise mark it "not tried".
  - Test each check on a rewritten version of the same bug. If it misses that, cut it.
  - Replay the finished checks over recent commits and report the false alarms.
  - Let an independent reviewer decide what to cut before finishing.
  - Limit parallel work, and delete exported copies of old commits along the way.
  - Set a size limit for the pull request, or ask for a plan to split it.
---

Look at every past bug and regression in {{repo}} and implement the CI checks that would have prevented them. Prefer simple checks like types and lint rules where possible. Make sure the checks are robust and won't quickly go stale as the codebase evolves. Hill climb until you find the guardrails that would have prevented 90% of past breakages.

Where to find past bugs: git log on {{main_branch}} for fix/revert commits (messages with "fix", "revert", "regression", "hotfix"), closed bug issues in {{issue_source}}, and the existing checks in {{checks_folder}} (don't redo a bug that already has a check).

For each candidate check:
1. Record which past bug(s) it covers (commit SHA or issue number).
2. Prove it: check out the commit just before the fix (the buggy state). The new check must FAIL there and PASS on current {{main_branch}}. If it can't be shown red on the real past bug, drop it or report it as unproven.
3. Keep it cheap (about 2 seconds), wire it into the existing CI/lint setup, and fix existing violations or grandfather them in a list that only shrinks.

Report the share of past bugs covered before and after, with the list of bugs. Work on a local branch. Do not push or open a PR without my OK. Don't touch {{off_limits}}.
