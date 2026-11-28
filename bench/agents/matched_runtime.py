"""Isolate concurrent runs, expose the release tools only in treatment, and audit actual calls."""
import collections
import json
import gzip
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]

def prepare(tools, binary):
    sdk = tools / "sdk"
    source = ROOT / "sdks/typescript"
    for name in ("dist", "templates", "bin"):
        shutil.copytree(source / name, sdk / name, dirs_exist_ok=True)
    shutil.copy(source / "package.json", sdk)
    shutil.copy(binary, tools / "native")
    for name, target, safe_ops in [
        ("pressjet", "native", "render|check|guide|--help|--version"),
        ("pressjet-template", "sdk/bin/pressjet-template.mjs", "render|check|--help"),
    ]:
        wrapper = tools / name
        wrapper.write_text(f'''#!/bin/sh
case "${{1:-}}" in
  {safe_ops}) op=$1 ;;
  *) op=other ;;
esac
"$(dirname "$0")/{target}" "$@"
status=$?
printf '%s %s %s\\n' '{name}' "$op" "$status" >> "$PRESSJET_BENCH_OPERATIONS"
exit "$status"
''')
        wrapper.chmod(0o755)


def isolate(args, work, agent, tools, arm, libraries):
    # Each CLI retains its normal login/state and a writable workspace. Isolating /tmp
    # prevents scripts created by concurrently running agents from overwriting each other.
    argv = ["bwrap", "--die-with-parent", "--ro-bind", "/", "/", "--dev-bind", "/dev", "/dev",
            "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", str(ROOT),
            "--bind", str(work), str(work), "--chdir", str(work)]
    # Codex may store an auth refresh or a trace; Claude uses its per-user settings store.
    state = Path.home() / (".codex" if agent == "codex" else ".claude")
    if state.exists():
        argv += ["--bind", str(state), str(state)]
    if libraries:
        argv += ["--ro-bind", str(libraries), str(libraries)]
    if arm == "pressjet":
        argv += ["--ro-bind", str(tools), str(tools)]
    return argv + ["--", *args]


def operation_counts(work):
    log = work / ".renderer-operations"
    counts = collections.Counter()
    if log.is_file():
        for line in log.read_text().splitlines():
            name, op, code = line.split()
            counts[f"{name} {op} ({code})"] += 1
    return dict(sorted(counts.items()))


def usage_events(events):
    """Public evidence contains counters and event types only. PDF content lives in out.pdf."""
    for event in events:
        kind = event.get("type")
        if event.get("subtype") == "init":
            yield {key: event[key] for key in ("type", "subtype", "model", "claude_code_version") if key in event}
        elif kind == "result":
            yield {key: event[key] for key in ("type", "subtype", "usage", "num_turns", "total_cost_usd", "is_error") if key in event}
        elif kind == "turn.completed":
            yield {"type": kind, "usage": event.get("usage", {})}
        elif kind == "assistant":
            for block in event.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    yield {"type": "tool_use", "name": block.get("name")}
        elif kind == "item.completed":
            yield {"type": kind, "item": {"type": event.get("item", {}).get("type")}}
        elif kind in ("error", "turn.failed"):
            yield {"type": kind}


def save_evidence(folder, private_dir, stream, stderr, events):
    private_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    with gzip.open(private_dir / "stdout.jsonl.gz", "wt") as dest:
        dest.write(stream)
    (private_dir / "stderr.log").write_text(stderr)
    with gzip.open(folder / "events.jsonl.gz", "wt") as dest:
        for event in usage_events(events):
            dest.write(json.dumps(event, separators=(",", ":")) + "\n")
