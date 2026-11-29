# Agent Skills

[`pressjet-pdf`](pressjet-pdf/SKILL.md) teaches an AI agent to make PDFs with the `pressjet`
command: the document format, the render command and how to act on the layout report. It follows
the open [Agent Skills](https://agentskills.io) format, so it works in Claude Code, Codex and the
other agents that read `SKILL.md` files.

The skill needs the `pressjet` binary on `PATH`. It needs no server and no network.

## Install

Copy the folder where your agent looks for skills:

| Agent | Folder |
| --- | --- |
| Claude Code, one project | `.claude/skills/pressjet-pdf/` |
| Claude Code, every project | `~/.claude/skills/pressjet-pdf/` |
| Codex | `.agents/skills/pressjet-pdf/` or `~/.codex/skills/pressjet-pdf/` |

## One source

The body of `SKILL.md` is the short guide the binary carries
(`crates/pressjet-server/src/skill.md`): the one command, an example and the rules that prevent
most mistakes. An agent reads a loaded skill again on every turn, so it stays short; the details
are in `pressjet guide <topic>`, which the agent runs only when it needs them. A test keeps the
skill and `skill.md` identical; edit `skill.md`, then run `scripts/sync-skill.sh`.
