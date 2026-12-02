"""Five static figures derived directly from the pilot CSVs and reference tables."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import numpy as np


NAMES = {"r10": "R10.0", "final": "Final Integration"}
COLORS = {"r10": "#19736f", "final": "#9e3a58"}
MARKERS = {"r10": "o", "final": "s"}


def draw(base, ids, solvers, budgets, records, cases, summaries, points, reference, profile):
    out = Path(base) / "analysis/figures"
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titleweight": "bold", "axes.labelcolor": "#323e49",
        "text.color": "#192632", "xtick.color": "#323e49", "ytick.color": "#323e49",
        "axes.edgecolor": "#b8c1c8", "grid.color": "#dfe5eb",
    })
    cumulative = {(r["entry"], r["budget_s"]): r for r in summaries if r["scope"] == "cumulative"}
    max_budget = max(budgets)

    def save(fig, name):
        fig.savefig(out / (name + ".png"), dpi=160, facecolor="white")
        plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.5), layout="constrained")
    ax = axes[0]
    counts = [len(profile), sum(r["supported"] == "True" for r in profile), len(ids)]
    ax.barh(["IWLS truth tables", "Within input limits", "Selected for pilot"], counts,
            color=["#8292a2", "#5b7291", "#19736f"])
    for i, v in enumerate(counts):
        ax.text(v + 2, i, f"{v}", va="center")
    ax.invert_yaxis()
    ax.set(xlim=(0, 1.1 * len(profile)), xlabel="Benchmark count", title="Dimensional compatibility")
    ax = axes[1]
    labels = ["Attempted", "Exited successfully", "Native passed", "ABC passed", "Fully verified"]
    y = np.arange(len(labels))
    total = max(cumulative[s, max_budget]["executions"] for s in solvers)
    for i, s in enumerate(solvers):
        r = cumulative[s, max_budget]
        values = [r[k] for k in ("executions", "successful_exits", "native_pass", "abc_pass", "verified")]
        positions = y + (i - 0.5) * 0.32
        ax.barh(positions, values, height=0.30, color=COLORS[s], label=NAMES[s])
        for v, pos in zip(values, positions):
            ax.text(v + total*0.02, pos, str(v), va="center", fontsize=8)
    ax.set(yticks=y, yticklabels=labels, xlim=(0, total*1.11), xlabel="Run count",
           title="Correctness coverage")
    ax.invert_yaxis()
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), frameon=False, fontsize=8)
    save(fig, "01_compatibility_correctness")

    fig, axes = plt.subplots(3, 4, figsize=(12, 8.3))
    fig.subplots_adjust(left=.10, right=.985, top=.87, bottom=.13, hspace=.44, wspace=.55)
    handles = [Line2D([0], [0], marker=MARKERS[s], color=COLORS[s], label=NAMES[s]) for s in solvers]
    handles.append(Line2D([0], [0], color="#7b8793", linestyle="--", label="Frozen VBS"))
    for ax, bench in zip(axes.flat, ids):
        for s in solvers:
            observed = [r for r in records if r["benchmark_id"] == bench and r["solver"] == s
                        and r["status"] == "verified"]
            ax.scatter([int(r["aig_depth"]) for r in observed], [max(1, int(r["aig_ands"])) for r in observed],
                       color=COLORS[s], marker=MARKERS[s], s=12, alpha=.35)
            frontier = [p for p in points if p["entry"] == s and p["benchmark_id"] == bench
                        and p["budget_s"] == max_budget]
            ax.plot([p["aig_depth"] for p in frontier], [max(1, p["aig_ands"]) for p in frontier],
                    color=COLORS[s], marker=MARKERS[s], markersize=4, linewidth=1.2)
        vbs, _ = reference[bench]
        ax.plot([d for d, *_ in vbs], [max(1, a) for _, a, *_ in vbs], color="#7b8793",
                linestyle="--", linewidth=1)
        ax.set_title(bench, fontsize=10, loc="left")
        ax.set_yscale("log")
        ax.xaxis.set_major_locator(MaxNLocator(4, integer=True))
        ax.grid(axis="y", alpha=.55)
    fig.supxlabel("ABC AIG logic depth", y=.065)
    fig.supylabel("ABC AND count (log scale)", x=.017)
    fig.suptitle("AIG quality across the 12 pilot benchmarks\n"
                 "Markers show verified runs. Lines show solver frontiers and the frozen reference.",
                 fontsize=12, y=.98)
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(.5, .008),
               ncols=3, frameon=False)
    save(fig, "02_aig_area_depth")

    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.65), layout="constrained")
    for s in solvers:
        for style, profile in [("-", "unit"), (":", "aig_proxy")]:
            rows = [r for r in summaries if r["scope"] == "individual" and r["entry"] == s
                    and r["profile"] == profile]
            axes[0].plot([r["budget_s"] for r in rows], [r["score"] for r in rows],
                         marker=MARKERS[s], color=COLORS[s], linestyle=style,
                         label=f"{NAMES[s]}, {'unit' if profile == 'unit' else 'AIG proxy'}")
        actual = [cumulative[s, b]["actual_s"] for b in budgets]
        scores = [cumulative[s, b]["score"] for b in budgets]
        axes[1].plot(actual, scores, color=COLORS[s], marker=MARKERS[s], label=NAMES[s])
        for b, t, a in zip(budgets, actual, scores):
            axes[1].annotate(f"{b}s", (t, a), xytext=(2, 6), textcoords="offset points", fontsize=8)
    axes[0].set(xscale="log", xticks=budgets, xticklabels=[str(b) for b in budgets],
                xlabel="Requested budget per run (s)", title="Individual runs")
    axes[1].set(xscale="log", xticks=[3, 5, 10, 20, 40], xticklabels=["3", "5", "10", "20", "40"],
                xlabel="Actual cumulative synthesis time across 12 cases (s)",
                title="Portfolios using both profiles")
    for ax in axes:
        ax.set_ylabel("Mean frozen VBS score")
        ax.set_ylim(0, 1.15 * max(r["score"] for r in summaries if r["scope"] != "published"))
        ax.grid(axis="y")
        ax.legend(loc="lower right", frameon=False, fontsize=8)
    save(fig, "03_quality_runtime")

    fig, ax = plt.subplots(figsize=(10.5, 4.05), layout="constrained")
    y = np.arange(len(ids))
    for i, s in enumerate(solvers):
        selected = {(r["benchmark_id"]): r for r in cases if r["scope"] == "cumulative"
                    and r["entry"] == s and r["budget_s"] == max_budget}
        ax.bar(y + (i-0.5)*0.36, [selected[b]["score"] for b in ids],
               width=0.34, color=COLORS[s], label=NAMES[s])
    ax.axhline(100, color="#7b8793", alpha=.8, linestyle="--", linewidth=1, label="Frozen VBS")
    ax.set(xticks=y, xticklabels=ids, xlabel="Benchmark", ylabel="Frozen VBS score",
           title="Casewise cumulative portfolios · 142 seconds allocated per solver and case")
    ax.grid(axis="y", alpha=.65)
    ax.legend(frameon=False, ncols=3)
    save(fig, "04_casewise_vbs")

    fig, ax = plt.subplots(figsize=(9.4, 5.2), layout="constrained")
    published = [(r["entry"], r["score"]) for r in summaries if r["scope"] == "published"]
    entries = sorted(published + [(s, cumulative[s, max_budget]["score"]) for s in solvers],
                     key=lambda e: (-e[1], e[0]))
    y = np.arange(len(entries))
    ax.barh(y, [v for _, v in entries], color=[COLORS.get(name, "#8091a4") for name, _ in entries])
    for i, (_, val) in enumerate(entries):
        ax.text(val + 0.75, i, f"{val:.2f}", va="center", fontsize=8)
    ax.invert_yaxis()
    ax.set(yticks=y, yticklabels=[NAMES.get(name, name) for name, _ in entries],
           xlim=(0, max(103, max(v for _, v in entries)+8)),
           xlabel="Mean frozen VBS score on the same 12 benchmark IDs",
           title="Pilot portfolios and historical participant results")
    ax.grid(axis="x", alpha=.65)
    save(fig, "05_same_subset_participants")
