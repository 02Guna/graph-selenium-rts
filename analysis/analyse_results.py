# Reproduces the summary tables, statistical tests and charts of Chapter 4
# from the three result files in ../results.
# Usage (from the repository root):  python analysis/analyse_results.py
# Needs: pandas, numpy, scipy, matplotlib
import os
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)

APPS = ["microblog", "bakerydemo", "babybuddy"]
NAMES = {"microblog": "Microblog", "bakerydemo": "Bakery Demo", "babybuddy": "Baby Buddy"}
SUITE = {"microblog": 20, "bakerydemo": 22, "babybuddy": 25}
C = ["C1", "C2", "C3", "C4"]
PAIRS = [("C1", "C2"), ("C1", "C3"), ("C1", "C4"), ("C2", "C3"), ("C2", "C4"), ("C3", "C4")]

# ---------- load ----------
d = pd.concat([pd.read_csv(os.path.join(RES, "experiment_%s.csv" % a)) for a in APPS], ignore_index=True)
d["failed_tests"] = d["failed_tests"].fillna("")
d["TSR"] = 100 * (1 - d.tests_selected / d.app.map(SUITE))

# fault-revealing tests: tests that failed in at least 3 of the 5 retest-all (C1) runs of a scenario
rev = {}
for (a, s), g in d[d.config == "C1"].groupby(["app", "scenario"]):
    cnt = {}
    for ft in g.failed_tests:
        for t in ft.split():
            cnt[t] = cnt.get(t, 0) + 1
    rev[(a, s)] = {t for t, c in cnt.items() if c >= 3}
d["true_detected"] = d.apply(lambda r: int(bool(set(r.failed_tests.split()) & rev[(r.app, r.scenario)])), axis=1)
d["spurious_failures"] = d.apply(lambda r: len(set(r.failed_tests.split()) - rev[(r.app, r.scenario)]), axis=1)

# ---------- summary tables ----------
def summary(x):
    g = x.groupby("config").agg(tests=("tests_selected", "mean"), TSR=("TSR", "mean"), FDR=("true_detected", "mean"),
                                time_mean=("time_s", "mean"), time_median=("time_s", "median"), time_sd=("time_s", "std"),
                                nav=("nav_actions", "mean"), logins=("logins", "mean"), browsers=("browser_starts", "mean"))
    g["FDR"] *= 100
    g["ETR_vs_C1"] = 100 * (1 - g.time_mean / g.loc["C1", "time_mean"])
    g["nav_reduction_vs_C1"] = 100 * (1 - g.nav / g.loc["C1", "nav"])
    return g.round(2)

with open(os.path.join(OUT, "summary.txt"), "w") as f:
    for scope in APPS + ["ALL"]:
        x = d if scope == "ALL" else d[d.app == scope]
        g = summary(x)
        f.write("== %s ==\n%s\nNSR C4 vs C3: %.1f%%\n\n" % (scope, g.to_string(), 100 * (1 - g.loc["C4", "nav"] / g.loc["C3", "nav"])))
    f.write("TSR by type of change (C2 vs C3):\n%s\n\n" % d[d.config.isin(["C2", "C3"])].groupby(["type", "config"]).TSR.mean().round(1).to_string())
    f.write("Runs with a failure of a test that does not reveal the fault: %d\n" % (d.spurious_failures > 0).sum())
print(open(os.path.join(OUT, "summary.txt")).read())

# ---------- statistics: Friedman + Wilcoxon (Holm) + Vargha-Delaney A12 ----------
def a12(x, y):
    x, y = np.asarray(x), np.asarray(y)
    m, n = len(x), len(y)
    r = stats.rankdata(np.concatenate([x, y]))
    return (r[:m].sum() / m - (m + 1) / 2) / n

rows = []
for scope in APPS + ["ALL"]:
    x = d if scope == "ALL" else d[d.app == scope]
    for col in ["time_s", "tests_selected", "nav_actions"]:
        tab = x.pivot_table(index=["app", "scenario"], columns="config", values=col, aggfunc="median")
        fr = stats.friedmanchisquare(*[tab[c] for c in C])
        ps = []
        for a, b in PAIRS:
            diff = tab[a] - tab[b]
            ps.append(1.0 if (diff == 0).all() else stats.wilcoxon(tab[a], tab[b], zero_method="zsplit").pvalue)
        order = np.argsort(ps); adj = [0] * len(ps); running = 0
        for i, k in enumerate(order):                       # Holm correction
            running = max(running, min(1, (len(ps) - i) * ps[k])); adj[k] = running
        for (a, b), p, q in zip(PAIRS, ps, adj):
            rows.append(dict(scope=scope, metric=col, friedman_chi2=round(fr.statistic, 2), friedman_p=fr.pvalue,
                             pair="%s vs %s" % (a, b), p=p, p_holm=q,
                             A12=round(a12(x[x.config == a][col], x[x.config == b][col]), 3)))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "statistics.csv"), index=False)

# ---------- charts ----------
COL = {"C1": "#257de0", "C2": "#f47230", "C3": "#00b894", "C4": "#f2a600"}
HAT = {"C1": "", "C2": "//", "C3": "..", "C4": "xx"}
LAB = {"C1": "C1 Retest-all", "C2": "C2 Change-based baseline", "C3": "C3 Graph selection",
       "C4": "C4 Graph selection + navigation"}
plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "hatch.color": "white"})

def grouped(col, ylabel, name, fmt):
    m = d.groupby(["app", "config"])[col].mean().unstack().loc[APPS]
    fig, ax = plt.subplots(figsize=(7.5, 3.6)); xs = np.arange(len(APPS)); w = 0.2
    for i, c in enumerate(C):
        bars = ax.bar(xs + (i - 1.5) * w, m[c], w * 0.9, color=COL[c], hatch=HAT[c], edgecolor="white", label=LAB[c])
        for b, v in zip(bars, m[c]):
            ax.text(b.get_x() + b.get_width() / 2, v, fmt % v, ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(xs); ax.set_xticklabels([NAMES[a] for a in APPS]); ax.set_ylabel(ylabel)
    ax.yaxis.grid(True, color="#e6e6e6"); ax.set_axisbelow(True)
    ax.legend(ncol=2, frameon=False, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, 1.25))
    fig.tight_layout(); fig.savefig(os.path.join(OUT, name), dpi=200); plt.close(fig)

grouped("tests_selected", "Mean tests executed", "tests_by_app.png", "%.1f")
grouped("time_s", "Mean execution time (s)", "time_by_app.png", "%.0f")
grouped("nav_actions", "Mean navigation steps", "nav_by_app.png", "%.0f")

fig, ax = plt.subplots(figsize=(6, 3.6))
bp = ax.boxplot([d[d.config == c].time_s for c in C], patch_artist=True, widths=0.55)
for p, c in zip(bp["boxes"], C):
    p.set_facecolor(COL[c]); p.set_hatch(HAT[c])
ax.set_xticklabels(["C1", "C2", "C3", "C4"]); ax.set_ylabel("Execution time per run (s)")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "time_boxplot.png"), dpi=200); plt.close(fig)
print("Statistics and charts written to", OUT)
