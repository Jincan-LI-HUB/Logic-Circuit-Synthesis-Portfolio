"""Make compact vector figures and generated IEEE table rows from derived evidence."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon

from analyze import HERE, METHODS, METRICS, REPEATS, THRESHOLDS

COLORS = dict(zip(METHODS, ("#687885", "#455f91", "#934c3a", "#226d65")))
MARKS = dict(zip(METHODS, ("x", "^", "s", "o")))
STYLES = dict(zip(METHODS, (":", "--", "-.", "-")))
SHORT = {"Z1": "Z1", "J51": "J51", "R10.0": "R10.0", "Integrated Final": "Integrated Final"}
TITLES = ("Weighted area", "Weighted delay", "Synthesis time")
DERIVED = HERE / "derived"
FIGURES = HERE / "figures"


def csv_rows(name):
    with (DERIVED / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def save(fig, name):
    fig.savefig(FIGURES / f"{name}.pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def legend(fig):
    handles = [Line2D([0], [0], color=COLORS[s], marker=MARKS[s],
                      linestyle=STYLES[s], label=SHORT[s], lw=1.1, ms=4) for s in METHODS]
    fig.legend(handles=handles, ncol=4, loc="lower center", bbox_to_anchor=(.5, .004),
               frameon=False, columnspacing=1.35)


def panels(height=3.3):
    fig, axes = plt.subplots(2, 3, figsize=(7.16, height))
    fig.subplots_adjust(left=.095, right=.965, bottom=.19, top=.88, hspace=.55, wspace=.36)
    return fig, axes


def aggregation(rows):
    fig, axes = panels()
    estimands = ("ratio_of_sums", "arithmetic_mean", "geometric_mean", "median")
    limits = {}
    for metric in METRICS:
        values = [1.0]
        values.extend(float(r[k]) for r in rows if r["metric"] == metric for k in estimands)
        low, high = min(values), max(values)
        padding = max(.08 * (high - low), .01)
        limits[metric] = (low - padding, high + padding)

    for i, rep in enumerate(REPEATS):
        for j, metric in enumerate(METRICS):
            ax = axes[i, j]
            ax.axhline(1, lw=.7, color="#a6b3c0")
            for r in rows:
                s = r["solver"]
                if int(r["repeat"]) == rep and r["metric"] == metric:
                    ax.plot(range(4), [float(r[k]) for k in estimands], color=COLORS[s], marker=MARKS[s],
                            ms=3.8, linewidth=0, markerfacecolor="white" if s == "J51" else COLORS[s])
            ax.set_xticks(range(4), ("Sum", "Mean", "Geo.", "Med."))
            ax.set_ylim(*limits[metric])
            if i == 0:
                ax.set_title(TITLES[j])
            if j == 0:
                ax.set_ylabel(f"Repeat {rep}\nRatio to R10.0")
    legend(fig)
    save(fig, "aggregation")


def profiles(rows):
    fig, axes = panels()
    for i, rep in enumerate(REPEATS):
        for j, metric in enumerate(METRICS):
            ax = axes[i, j]
            for solver in METHODS:
                pts = [(float(r["ratio"]), int(r["count"])/int(r["cases"])) for r in rows
                       if int(r["repeat"]) == rep and r["metric"] == metric and r["solver"] == solver
                       and float(r["ratio"]) <= 2]
                ax.step([v[0] for v in pts]+[2], [v[1] for v in pts]+[pts[-1][1]], where="post",
                        color=COLORS[solver], linestyle=STYLES[solver], lw=1.2)
                ax.scatter([1], [pts[0][1]], color=COLORS[solver], marker=MARKS[solver], s=8, zorder=3)
            ax.set(xlim=(.99, 2.01), ylim=(-.035, 1.035), xticks=[1, 1.25, 1.5, 2],
                   yticks=[0, .25, .5, .75, 1])
            if i == 0:
                ax.set_title(TITLES[j])
            else:
                ax.set_xlabel("Factor over observed best")
            if j == 0:
                ax.set_ylabel(f"Repeat {rep}\nFraction of cases")
    legend(fig)
    save(fig, "performance_profiles")


def pareto_and_slack(rows, paired, results):
    fig, axes = panels(3.6)
    fig.subplots_adjust(left=.095, right=.965, bottom=.19, top=.89, hspace=.65, wspace=.49)
    max_slack = max(int(row["delay_slack"]) for row in paired)
    for i, rep in enumerate(REPEATS):
        s = results[str(rep)]
        for solver in METHODS:
            values = {r["metric"]: float(r["total"]) for r in rows if
                      r["solver"] == solver and int(r["repeat"]) == rep}
            ga, _, gt = s["geometric_vectors"][solver]
            for j, (x, y, space) in enumerate((
                (values["runtime_ms"]/1000, values["area"]/1e6, "summed_area_runtime"),
                (gt, ga, "geometric_area_runtime")
            )):
                ax = axes[i, j]
                if solver in s["pareto"][space]:
                    ax.scatter(x, y, marker="o", s=94, facecolor="none", edgecolor="#a6b3c0", lw=.9)
                ax.scatter(x, y, marker=MARKS[solver], s=29, color=COLORS[solver])
            slack = sorted(int(r["delay_slack"]) for r in paired if
                           r["solver"] == solver and int(r["repeat"]) == rep)
            uniq = sorted(set(slack))
            axes[i, 2].step([0]+uniq, [0]+[sum(v <= x for v in slack)/len(slack) for x in uniq],
                            where="post", color=COLORS[solver], linestyle=STYLES[solver], lw=1.1)
        axes[i, 0].set(xlim=(5, 42), ylim=(.835, 1.17),
                       ylabel=f"Repeat {rep}\nTotal area (million)")
        axes[i, 1].set(xlim=(.4, 4.6), ylim=(.835, 1.07), ylabel="Geometric area")
        axes[i, 2].set(xlim=(-1, max_slack + 2), ylim=(-.025, 1.04), ylabel="Fraction of cases")
        if not i:
            for j, title in enumerate(("Total area and time", "Geometric area and time", "Circuit slack")):
                axes[i, j].set_title(title)
    for j, label in enumerate(("Total runtime (s)", "Geometric runtime", "Target minus delay")):
        axes[-1, j].set_xlabel(label)
    legend(fig)
    save(fig, "pareto_and_slack")


def simplex(results):
    fig, axes = plt.subplots(1, 2, figsize=(6.85, 2.75))
    fig.subplots_adjust(left=.035, right=.965, bottom=.15, top=.87, wspace=.21)
    height = 3**.5/2

    def xy(triple):
        a, d, t = triple
        return a + .5*t, height*t

    for rep, ax in zip(REPEATS, axes):
        regions = results[str(rep)]["preference"]
        for solver, face, hatch in (("J51", "#dce6f1", "/"), ("Integrated Final", "#cde2d7", "")):
            geometry = regions[solver]
            verts = [xy(v) for v in geometry["vertices"]]
            ax.add_patch(Polygon(verts, facecolor=face, edgecolor=COLORS[solver], lw=.85, hatch=hatch))
            ax.text(*((.48, .32) if solver == "J51" else (.768, .034)),
                    f"{geometry['simplex_share']:.2%}", ha="center", va="center", weight="bold")
        for label, xpos, ypos in (("Delay", 0, -.05), ("Area", 1, -.05), ("Runtime", .5, height+.043)):
            ax.text(xpos, ypos, label, ha="center", va="center")
        ax.set(xlim=(-.1, 1.1), ylim=(-.08, .97), aspect="equal", title=f"Repeat {rep}")
        ax.axis("off")
    fig.legend(handles=[Polygon([[0, 0]], facecolor="#dce6f1", edgecolor=COLORS["J51"], hatch="/", label="J51"),
                        Polygon([[0, 0]], facecolor="#cde2d7", edgecolor=COLORS["Integrated Final"],
                                label="Integrated Final")],
               ncol=2, loc="lower center", bbox_to_anchor=(.5, .005), frameon=False)
    save(fig, "weight_simplex")


def latex_tables(results):
    parts = [r"% Generated from analysis.json by secondary_analysis/figures.py.",
             r"\newcommand{\GeometricRows}{%"]
    for i, rep in enumerate(REPEATS):
        if i:
            parts.append(r"\midrule")
        for s, vector in results[str(rep)]["geometric_vectors"].items():
            parts.append(" & ".join([str(rep), s, *(f"{v:.6f}" for v in vector)]) + r" \\%")
    parts.extend([r"}", r"\newcommand{\ProfileRows}{%"])
    for rep in REPEATS:
        for metric, title in zip(METRICS, ("Area", "Delay", "Runtime")):
            counts = results[str(rep)]["thresholds"]
            label = [str(rep), title]
            # One row per factor and one column per metric and solver would be very wide.
            parts.append(" & ".join(label + [
                "/".join(str(counts[s][metric][f"{float(t):.2f}"]) for t in THRESHOLDS)
                for s in METHODS]) + r" \\%")
        if rep == 1:
            parts.append(r"\midrule")
    parts.extend([r"}", ""])
    (DERIVED / "tables.tex").write_text("\n".join(parts), encoding="utf-8")


def main():
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42,
                         "text.color": "#253746", "axes.labelcolor": "#253746",
                         "axes.spines.right": False, "axes.spines.top": False,
                         "axes.grid": True, "grid.color": "#e4eaeb", "grid.linewidth": .6,
                         "axes.axisbelow": True})
    rows = csv_rows("aggregation.csv")
    results = json.loads((DERIVED / "analysis.json").read_text(encoding="utf-8"))["by_repeat"]
    aggregation(rows)
    profiles(csv_rows("profile_steps.csv"))
    pareto_and_slack(rows, csv_rows("paired_ratios.csv"), results)
    simplex(results)
    latex_tables(results)
    print("Exported four vector figures and two generated TeX table bodies")


if __name__ == "__main__":
    main()
