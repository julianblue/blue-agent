# blue-agent

Prompts for AI agents, each with what it delivers and how well it worked.

<!-- prompts:start -->
| Prompt | What it does | Status | Score | Runs |
|---|---|---|---|---|
| [agent-friction-audit](prompts/agent-friction-audit.md) | Have an agent run a repo's setup, lint, type checks and tests, then rank every friction point by time lost. | tested | 8.2 | 1 |
| [regression-guardrails](prompts/regression-guardrails.md) | Study a repo's past bugs and add cheap CI checks that would have stopped them. | tested | 5.5 | 1 |
<!-- prompts:end -->

## Use a prompt

Open the file, copy everything below the second `---`, and fill in the `{{placeholders}}`. The `inputs` list says what each one means.

## Scores

Each run gets four scores from 1 to 10. The table shows their average for the current version.

| Score | Question |
|---|---|
| goal | Did it reach what it set out to do? |
| trust | Can you rely on what it reports? |
| quality | How good is the output? |
| cost | How cheap was it? 10 is cheap. |

Scores are a judgement, not a benchmark. Changing the prompt text raises its version, and the new version counts as untested until it has run.

## Add or update a prompt

Set up a clone once:

```sh
git config core.hooksPath .githooks
$EDITOR .blocked-words   # names that must never be published, one per line; not committed
```

Then copy a file in `prompts/`, edit it, and run:

```sh
uv run scripts/prompts.py check --write            # validate and update the table above
uv run scripts/prompts.py score <name> 7 8 6 5     # add a run: goal trust quality cost
uv run scripts/prompts.py runs <name>              # your own runs, read from local omp sessions
```

The allowed fields are in [`schema/prompt.schema.json`](schema/prompt.schema.json). Dates, models, projects and costs of runs stay out of this repo; `runs` only prints them on your machine.
