"""Reproducible evaluation on SIMULATED data. Run: python evaluate.py [--n 200] [--seed 7]"""
import argparse, json, os, time
from crashsense.simulator import SCENARIOS, CONDITIONS, generate, DUR_S
from crashsense.detector import run_stream


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200, help="runs per scenario per condition")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    t0 = time.time()
    res = {}
    for cond in CONDITIONS:
        res[cond] = {}
        for sc, positive in SCENARIOS.items():
            hits = 0
            for i in range(a.n):
                seed = a.seed * 1_000_003 + i * 97 + len(sc) * 13 + sum(map(ord, sc + cond))
                hits += 1 if run_stream(generate(sc, cond, seed)) else 0
            res[cond][sc] = hits / a.n

    summary = {}
    lines = ["# Evaluation results (SIMULATED data)", "",
             f"{a.n} simulated runs per scenario per condition, seed {a.seed}. "
             "Each cell = fraction of runs on which an alert was raised.", ""]
    for cond, r in res.items():
        pos = [s for s, p in SCENARIOS.items() if p]
        neg = [s for s, p in SCENARIOS.items() if not p]
        recall = sum(r[s] for s in pos) / len(pos)
        fpr_all = sum(r[s] for s in neg) / len(neg)
        neg_easy = [s for s in neg if s != "phone_falls_while_riding"]
        fpr_easy = sum(r[s] for s in neg_easy) / len(neg_easy)
        tp = sum(r[s] for s in pos); fp = sum(r[s] for s in neg)
        precision = tp / (tp + fp) if tp + fp else 0.0   # equal-weighted scenarios
        summary[cond] = dict(crash_recall=round(recall, 3), false_alert_rate_avg_negative=round(fpr_all, 3),
                             false_alert_rate_excl_hard_negative=round(fpr_easy, 3),
                             precision_equal_weight=round(precision, 3),
                             normal_ride_false_alerts=r["normal_ride"])
        lines += [f"## {cond}", "", "| Scenario | Truth | Alert rate |", "|---|---|---|"]
        for s, p in SCENARIOS.items():
            lines.append(f"| {s} | {'CRASH' if p else 'not a crash'} | {r[s]:.1%} |")
        lines += ["", f"Crash recall (mean of 3 crash types): **{recall:.1%}**  ",
                  f"False-alert rate (mean of 6 non-crash types): **{fpr_all:.1%}**  ",
                  f"False-alert rate excluding the hard negative `phone_falls_while_riding` (mean of 5): **{fpr_easy:.1%}**", ""]
    lines += ["## Reading these numbers honestly", "",
              "- All data is synthetic; thresholds were tuned on the same generator, so real-world performance WILL be lower.",
              "- `phone_falls_while_riding` is a deliberate hard negative that a phone-only system cannot separate from a crash.",
              "- `pocket_carry` shows the cost of an unreliable orientation signal and damped impacts.",
              f"- Each simulated window is {DUR_S:.0f} s; false-alert rates are per event window, not per ride-hour.", ""]
    os.makedirs("results", exist_ok=True)
    open("results/results.md", "w").write("\n".join(lines))
    json.dump({"n": a.n, "seed": a.seed, "per_scenario": res, "summary": summary},
              open("results/results.json", "w"), indent=2)
    try:
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        conds = list(res); x = range(len(conds)); w = 0.38
        fig, ax = plt.subplots(figsize=(7, 3.6))
        ax.bar([i - w/2 for i in x], [summary[c]["crash_recall"] * 100 for c in conds], w, label="Crash recall", color="#1f7a4d")
        ax.bar([i + w/2 for i in x], [summary[c]["false_alert_rate_excl_hard_negative"] * 100 for c in conds], w, label="False-alert rate (excl. hard negative)", color="#c0392b")
        ax.set_xticks(list(x)); ax.set_xticklabels(conds); ax.set_ylabel("%"); ax.set_ylim(0, 105)
        ax.set_title("CrashSense on simulated data"); ax.legend(); fig.tight_layout()
        fig.savefig("results/results.png", dpi=150)
    except Exception as e:  # matplotlib optional
        print("chart skipped:", e)
    print("\n".join(lines))
    print(f"done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
