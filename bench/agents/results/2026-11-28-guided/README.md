# Guided reuse of an installed dispatch layout

This follow-up tests what happens when an app tells the agent which reviewed template implements its dispatch slips. The natural-discovery study records what an agent chooses unaided. Some early sessions in that study wrote a native document even though a matching starter layout was available. We specified this follow-up after seeing those choices.

Use exactly the same two dispatch tasks, agents, model profiles, PDF checks and tools as the [72-session benchmark](../2026-11-28-matched/README.md). Append this one instruction to the task-neutral prompt for the guided sessions:

> This app already has a reviewed layout for this task. Use `pressjet-template render dispatch-slips labels.json out.pdf` to apply it.

The agent must still produce and check the file. We retain all three attempts per agent and size, including errors or ignored instructions. Comparisons use the default dispatch sessions from the primary study, which ran earlier. The application has already paid the design cost of this layout. Any application with a suitable saved PDF generator can reuse it. This sample measures that workflow with Pressjet. It is reported separately from the four general-purpose tasks.

## Evidence and reproduction

The [observed comparisons](tables.md) and [means per cell](summary.csv) use arithmetic means over every attempt.
[Per-run records](runs.csv) link the actual PDFs and provider events. Fresh input excludes cache reads.
Claude's USD is the CLI cost estimate. Codex does not provide a USD figure.

Use the same machine setup, tool versions, library directory and model arguments as the primary study.
For each agent, choose a fresh private work directory and a new result name. For example, run
Claude with the following flags, then run Codex with `--agents codex --codex-model gpt-6.1-terra`
in place of the Claude flags, using the same result name and a new work directory.

```sh
python3 bench/agents/run.py --matched --preset-hint --arms pressjet --agents claude \
  --claude-model claude-sonnet-5-5 --tasks dispatch-1 dispatch-200 --repetitions 3 \
  --jobs 2 --timeout 480 --libraries "$libs" --work "$(mktemp -d)" --name my-guided-run
```

To recheck the published results locally, without calling a model:

```sh
python3 bench/agents/guided_stats.py bench/agents/results/2026-11-28-matched \
  bench/agents/results/2026-11-28-guided
```
