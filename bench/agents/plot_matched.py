"""Plot all measured sessions in the matched benchmark. Requires matplotlib."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import EngFormatter, MaxNLocator

TASKS = {"invoice": "Invoice", "report": "Report", "datasheet": "Data sheet",
         "contract": "Contract", "dispatch-1": "1 dispatch slip", "dispatch-200": "200 dispatch slips"}
AGENTS = {"claude": "Claude Code", "codex": "Codex"}
ARMS = {"baseline": ("Default", "#65768d", "D", -0.12),
        "pressjet": ("With Pressjet", "#00776d", "o", 0.12)}


def plot(folder):
    rows = [json.loads(p.read_text()) for p in sorted((folder / "runs").rglob("run.json"))]
    if len(rows) != len(AGENTS) * len(TASKS) * len(ARMS) * 3:
        raise ValueError("Expected three attempts per agent, task and arm")
    valid = [r for r in rows if r["usageReported"]]
    if not valid:
        raise ValueError("No provider usage to plot")
    fig, axes = plt.subplots(2, 2, figsize=(11.3, 7.3), sharey=True)
    fig.subplots_adjust(left=0.15, right=0.965, bottom=0.105, top=0.80, hspace=0.56, wspace=0.12)
    fig.suptitle("PDF generation with Claude Code and Codex", x=0.15, y=0.975, ha="left",
                 fontsize=21, fontweight="bold", color="#192d37")
    fig.text(0.15, 0.915, "One point per session    •    Three repetitions per task and configuration",
             color="#42545f", fontsize=11)
    handles = [Line2D([], [], linestyle="", color=color, marker=marker, markersize=6, label=label)
               for label, color, marker, _ in ARMS.values()]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.14, 0.899), ncol=2,
               frameon=False, fontsize=10)
    for col, (metric, caption) in enumerate((("inputTokens", "Input tokens, including cached"),
                                             ("outputTokens", "Output tokens"))):
        maximum = max(r[metric] for r in valid) * 1.06
        for row, (agent, name) in enumerate(AGENTS.items()):
            ax = axes[row, col]
            ax.set_title(f"{name}  ·  {caption}", loc="left", fontsize=11, fontweight="bold", pad=12)
            for idx, task in enumerate(TASKS):
                for arm, (_, color, marker, offset) in ARMS.items():
                    group = [r for r in valid if r["agent"] == agent and r["task"] == task and r["arm"] == arm]
                    values = [r[metric] for r in group]
                    heights = [idx + offset + (r["repetition"] - 2) * 0.045 for r in group]
                    ax.scatter(values, heights, c=color, marker=marker, s=27, edgecolors="white",
                               linewidths=0.5, zorder=3)
            ax.axhline(3.5, color="#aebbc1", lw=0.8, linestyle=(0, (3, 4)))
            ax.set_yticks(range(len(TASKS)), TASKS.values())
            ax.set_ylim(len(TASKS) - 0.55, -0.45)
            ax.set_xlim(0, maximum)
            ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
            ax.xaxis.set_major_formatter(EngFormatter(sep=""))
            ax.set_axisbelow(True)
            ax.grid(axis="x", color="#dde3e7", lw=0.8)
            ax.tick_params(axis="both", colors="#42545f", labelsize=9, length=0, pad=5)
            for side in ("top", "left", "right"):
                ax.spines[side].set_visible(False)
            ax.spines["bottom"].set_color("#aebbc1")
    fig.text(0.15, 0.028, f"{len(valid)} sessions with reported usage out of {len(rows)} attempts. "
             "The dispatch tasks match an available layout.", fontsize=9, color="#42545f")
    fig.savefig(folder / "tokens-by-task.png", dpi=160, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    plot(parser.parse_args().folder)
