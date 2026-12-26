# Turn past bugs into CI guardrails

Have a coding agent study the bugs a codebase already had, then add cheap CI checks that would have stopped them.

**Score: 6/10**, from one run on a large production codebase (Python backend, TypeScript client). The scores are a judgement, not a benchmark.

| What | Score | Why |
|---|---|---|
| Reaches its stated goal | 3 | It asks for 90% of past bugs. The run proved under 20%, up from about 5%. |
| Trustworthy results | 9 | Every check has to fail on the real buggy commit, so weak claims get dropped. |
| Quality of the checks | 7 | Good after an independent review. The review cut almost half of them as brittle. |
| Side benefits | 8 | The new checks also found bugs that were still live, including a crash. |
| Cost | 3 | About three hours with many parallel agents, and heavy on CPU and disk. |

## What it delivers

- A list of past bugs with their causes, and which check covers each one.
- Coverage before and after, counting only proven checks.
- Lint rules, stricter type checks and small custom checks, wired into CI.
- Baselines for existing violations that can only shrink.
- A local branch and a draft pull request text. Nothing is pushed.

## When to use it

- **Good fit:** a repo with a long fix history, working CI, and bugs that repeat in shape.
- **Poor fit:** a young repo, or one where most bugs are wrong business rules, model behaviour or outside services. Cheap checks rarely catch those.

## Prompt

Replace the parts in `<angle brackets>`.

```text
Look at every past bug and regression in <repo> and implement the CI checks that would have prevented them. Prefer simple checks like types and lint rules where possible. Make sure the checks are robust and won't quickly go stale as the codebase evolves. Hill climb until you find the guardrails that would have prevented 90% of past breakages.

Where to find past bugs: git log on <main branch> for fix/revert commits (messages with "fix", "revert", "regression", "hotfix"), closed bug issues in <issue tracker or labels>, and the existing checks in <folder with current checks> (don't redo a bug that already has a check).

For each candidate check:
1. Record which past bug(s) it covers (commit SHA or issue number).
2. Prove it: check out the commit just before the fix (the buggy state). The new check must FAIL there and PASS on current <main branch>. If it can't be shown red on the real past bug, drop it or report it as unproven.
3. Keep it cheap (about 2 seconds), wire it into the existing CI/lint setup, and fix existing violations or grandfather them in a list that only shrinks.

Report the share of past bugs covered before and after, with the list of bugs. Work on a local branch. Do not push or open a PR without my OK. Don't touch <files that are off limits>.
```

## Suggested additions

These lines come from what went wrong in the run. They are not part of the score, because the prompt has not been rerun with them.

```text
- Treat 90% as a direction, not a target to hit. Stop when new checks become noisy, and report the honest number.
- Work in a separate git worktree. Never switch branches or stash in my checkout.
- Freeze the list of past bugs before writing any check, so the total can't shift.
- Before calling a bug uncatchable, write a trial check and run it. Otherwise mark it "not tried".
- Test each check on a differently written version of the same bug. If it misses that, cut it.
- Run the finished checks over the last <80> commits and report the false alarms.
- Have an independent reviewer decide what to cut before you finish.
- Limit parallel work, and delete exported copies of old commits as you go.
- Keep the pull request under <600> added lines, or propose how to split it.
```

## Why it works

- **Proof on the buggy commit** is the most valuable line. It separates checks that would have helped from checks that only sound useful.
- **"Drop it or report it as unproven"** gives the agent an honest way out, so it has less reason to inflate the result.
- **A list that only shrinks** lets strict checks start today without fixing every old violation first.
