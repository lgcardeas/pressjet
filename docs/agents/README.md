# Pressjet for AI agents

An agent that can run a command can make a PDF with Pressjet: it writes the document as JSON,
runs one command, and reads a report that says what is wrong and how to fix it. No server, no
network, no PDF library, and no code written by the model has to run to draw the page.

## Export from application data

When the app already has the rows or prose, send the model a field contract and a layout brief.
Save its template and bind the real data in the app. A known layout can render again with zero
model calls. The Node SDK includes `pressjet-template` to render or check these documents and
three starter layouts. [Workflow, prompt and limits](templates.md)

## The three pieces

1. **The binary.** `pressjet render doc.json -o out.pdf` writes the PDF and prints the layout
   report. `pressjet check doc.json` prints the report only. `--png page --scale 0.6 --pages 1,3`
   writes chosen pages as images when the agent needs to look.
2. **The guide.** `pressjet guide` prints the format, the rules that prevent most mistakes and the
   meaning of each diagnostic, in about 1,200 words. It is
   [crates/pressjet-server/src/guide.md](../../crates/pressjet-server/src/guide.md).
3. **The Agent Skill.** [skills/pressjet-pdf](../../skills/README.md) carries a short version of
   the guide as a `SKILL.md`, so Claude Code, Codex and other agents that read skills pick it up
   when a task asks for a PDF. It sends the agent to `pressjet guide <topic>` for the rest.

## The loop

```text
write doc.json (by hand, or with a short script for documents built from data)
pressjet render doc.json -o out.pdf
  out.pdf: 4 pages, 1 error
  error missing_glyph at /children/0/children/2 (page 4): 1 character(s) have no glyph ...: U+4E2D
    fix: Replace them with characters the fonts cover ...
edit the node the pointer names, render again
  out.pdf: 4 pages, no layout problems
```

The report is the reason this is cheaper than writing a program. A page preview costs a model
about 1,200 to 2,800 input tokens; a diagnostic costs about 40 and names the node to change. What
each code means, exactly, is in [layout-report.md](../layout-report.md).

## Over HTTP

A system that calls the server instead of the binary has the same report at `POST /v1/check`
(same body as `/v1/generate`; see [spec/openapi.yaml](../../spec/openapi.yaml)). A document that
cannot be rendered answers 200 with a report that lists everything refused.

## What is measured

[bench/agents](../../bench/agents/README.md) runs Claude Code and Codex on four PDF tasks with and
without Pressjet and publishes every transcript, every PDF and the checks that judged them.

## What comes next

[plan.md](plan.md): MCP inside the binary, hosted template storage, and the open specification of the
document format and the layout report.
