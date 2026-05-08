"""
compare_scenarios.py
====================
Runs BOTH scenarios in one script and produces clean comparison graphs:

  Graph 1: S1 vs S2 — ACF-SMP Cost improvement over Random (%)
           across all N values, for each k
           -> compare_cost_improvement.png

  Graph 2: S1 vs S2 — Diamond wait time vs k (best-tier analysis)
           -> compare_diamond_wait.png

  Graph 3: S1 vs S2 — Free wait time vs k (worst-tier analysis)
           -> compare_free_wait.png

  Graph 4: Side-by-side avg wait per tier — S1 vs S2 (for N=20 and N=80)
           -> compare_priority_wait.png

  Graph 5: ACF-SMP cost vs k for all N — S1 and S2 on same axes
           -> compare_cost_all_N.png
"""

import os, random
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import defaultdict

from priority_scheduler import Request, PriorityScheduler
from network_env        import EdgeNetwork
from algorithms         import ModelPlacement
import networkx as nx

# ── Config ────────────────────────────────────────────────────────────────────
DATASET_PATH   = os.path.join(os.path.dirname(__file__), "archive", "insurance.csv")
ALPHA          = 0.8
FIXED_REQUESTS = 20
REQ_MIN        = 10
REQ_MAX        = 15
N_VALUES       = [20, 40, 60, 80]
K_VALUES       = [3, 6, 9, 12]
RANDOM_SEED    = 42
RUNS           = 50

SUBSCRIPTION_ORDER = ["Diamond", "Platinum", "Gold", "Silver", "Free"]
PRIORITY_MAP = {
    "Diamond":  {"priority_level": 1, "priority_name": "CRITICAL",   "weight": 5},
    "Platinum": {"priority_level": 2, "priority_name": "ULTRA_HIGH", "weight": 4},
    "Gold":     {"priority_level": 3, "priority_name": "HIGH",       "weight": 3},
    "Silver":   {"priority_level": 4, "priority_name": "MEDIUM",     "weight": 2},
    "Free":     {"priority_level": 5, "priority_name": "LOW",        "weight": 1},
}
TIER_COLORS = {
    "Diamond": "#c0392b", "Platinum": "#e67e22",
    "Gold":    "#f39c12", "Silver":   "#27ae60", "Free": "#2980b9",
}
TIER_MARKERS = {"Diamond": "D", "Platinum": "^", "Gold": "s", "Silver": "o", "Free": "v"}
REQUESTS_PER_TIER = FIXED_REQUESTS // len(SUBSCRIPTION_ORDER)  # = 4

# ── Styling ───────────────────────────────────────────────────────────────────
S1_COLOR  = "#e74c3c"   # red for scenario 1
S2_COLOR  = "#2980b9"   # blue for scenario 2
S1_LABEL  = "Scenario 1 (Fixed 20 req)"
S2_LABEL  = "Scenario 2 (Variable 10–15 req)"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})

# ── Load dataset ──────────────────────────────────────────────────────────────
def assign_subscription(row):
    age, bmi, smoker, charge = row["age"], row["bmi"], row["smoker"] == "yes", row["charges"]
    if smoker and age >= 50 and bmi >= 30: return "Diamond"
    if charge > 40000:                     return "Diamond"
    if smoker or age >= 55:                return "Platinum"
    if charge > 20000:                     return "Platinum"
    if bmi >= 30 and age >= 40:            return "Gold"
    if charge > 10000:                     return "Gold"
    if age >= 30:                          return "Silver"
    return "Free"

print("Loading dataset...")
raw_df = pd.read_csv(DATASET_PATH)
raw_df["subscription"]   = raw_df.apply(assign_subscription, axis=1)
raw_df["priority_level"] = raw_df["subscription"].map(lambda s: PRIORITY_MAP[s]["priority_level"])
raw_df["weight"]         = raw_df["subscription"].map(lambda s: PRIORITY_MAP[s]["weight"])
raw_df["query_kb"]       = (raw_df["charges"] / 500).clip(1, 500).round().astype(int)
tier_pool = {tier: raw_df[raw_df["subscription"] == tier].to_dict("records")
             for tier in SUBSCRIPTION_ORDER}
print(f"  Tier pools: { {t: len(tier_pool[t]) for t in SUBSCRIPTION_ORDER} }\n")

def distribute_evenly(total, n=5):
    base, rem = divmod(total, n)
    return [base + 1 if i < rem else base for i in range(n)]

def run_one_common(N, k, seed, node_weights, node_tier_counts):
    """Core simulation shared by both scenarios."""
    random.seed(seed); np.random.seed(seed)

    connectivity_prob = min(0.5, 12.0 / N)
    net          = EdgeNetwork(num_nodes=N, connectivity_prob=connectivity_prob)
    teacher_node = random.randint(0, N - 1)
    placement    = ModelPlacement(net)

    student_nodes_acf, acf_cost = placement.run_acf_smp(k, teacher_node, ALPHA, node_weights)
    _,                 rnd_cost = placement.run_random(k, teacher_node, ALPHA, node_weights)

    G = net.graph
    def ns(nid):
        best, bd = teacher_node, float("inf")
        for s in student_nodes_acf:
            try:
                d = nx.shortest_path_length(G, nid, s, weight="weight")
                if d < bd: bd, best = d, s
            except: pass
        return best

    node_to_model   = {n: ns(n) for n in range(N)}
    all_model_nodes = list(student_nodes_acf) + [teacher_node]
    schedulers      = {n: PriorityScheduler(n) for n in all_model_nodes}

    arrival = 0.0
    for node_id in range(N):
        target, idx = node_to_model[node_id], 0
        for tier in SUBSCRIPTION_ORDER:
            pool  = tier_pool[tier]
            count = node_tier_counts[node_id][tier]
            for r in range(count):
                user = pool[r % len(pool)]
                schedulers[target].enqueue(Request(
                    device_id      = f"N{node_id:02d}-{tier[:3]}-R{r}",
                    device_type    = "HealthQuery",
                    subscription   = tier,
                    priority_level = PRIORITY_MAP[tier]["priority_level"],
                    weight         = PRIORITY_MAP[tier]["weight"],
                    node_id        = node_id,
                    data_size_kb   = int(user["query_kb"]),
                    arrival_time   = arrival + idx * 0.05,
                ))
                idx += 1
        arrival += 0.01

    for sched in schedulers.values():
        sched.process_all()

    agg = defaultdict(lambda: {"count": 0, "wait": 0.0})
    for sched in schedulers.values():
        for tier, s in sched.get_stats().items():
            agg[tier]["count"] += s["count"]
            agg[tier]["wait"]  += s["avg_wait_sec"] * s["count"]

    tier_waits = {sub: (agg[sub]["wait"] / agg[sub]["count"]
                        if agg[sub]["count"] > 0 else 0.0)
                  for sub in SUBSCRIPTION_ORDER}
    return acf_cost, rnd_cost, tier_waits

def run_scenario1(N, k, seed):
    base_weight = sum(PRIORITY_MAP[t]["weight"] * REQUESTS_PER_TIER for t in SUBSCRIPTION_ORDER)
    node_weights = {n: max(10, int(np.random.poisson(base_weight))) for n in range(N)}
    node_tier_counts = {n: dict(zip(SUBSCRIPTION_ORDER,
                        [REQUESTS_PER_TIER]*5)) for n in range(N)}
    return run_one_common(N, k, seed, node_weights, node_tier_counts)

def run_scenario2(N, k, seed):
    random.seed(seed); np.random.seed(seed)
    node_req_count = {n: random.randint(REQ_MIN, REQ_MAX) for n in range(N)}
    node_tier_counts = {n: dict(zip(SUBSCRIPTION_ORDER,
                        distribute_evenly(node_req_count[n]))) for n in range(N)}
    node_weights = {n: sum(PRIORITY_MAP[t]["weight"] * node_tier_counts[n][t]
                           for t in SUBSCRIPTION_ORDER) for n in range(N)}
    return run_one_common(N, k, seed, node_weights, node_tier_counts)

# ==============================================================================
#  Run Both Scenarios
# ==============================================================================
# results[scenario][N][k] = {acf, rnd, improve, waits}
results = {"S1": {}, "S2": {}}

for label, run_fn in [("S1", run_scenario1), ("S2", run_scenario2)]:
    scenario_name = "Scenario 1 (Fixed)" if label == "S1" else "Scenario 2 (Variable)"
    print(f"\n{'='*60}")
    print(f"  Running {scenario_name}")
    print(f"{'='*60}")

    for N in N_VALUES:
        results[label][N] = {}
        print(f"\n  N = {N}")
        for k in K_VALUES:
            run_acf, run_rnd = [], []
            run_waits = {sub: [] for sub in SUBSCRIPTION_ORDER}

            for run in range(RUNS):
                acf, rnd, tw = run_fn(N, k, seed=RANDOM_SEED + run)
                run_acf.append(acf); run_rnd.append(rnd)
                for sub in SUBSCRIPTION_ORDER:
                    run_waits[sub].append(tw[sub])

            avg_acf = np.mean(run_acf)
            avg_rnd = np.mean(run_rnd)
            improv  = (avg_rnd - avg_acf) / avg_rnd * 100
            avg_w   = {sub: np.mean(run_waits[sub]) for sub in SUBSCRIPTION_ORDER}

            results[label][N][k] = {
                "acf": avg_acf, "rnd": avg_rnd,
                "improve": improv, "waits": avg_w,
            }
            print(f"    k={k}: ACF={avg_acf:.1f}  RND={avg_rnd:.1f}  "
                  f"Improv={improv:+.1f}%  "
                  f"D-wait={avg_w['Diamond']:.3f}s  F-wait={avg_w['Free']:.3f}s")

# ==============================================================================
#  Graph 1  : Cost Improvement (%) — S1 vs S2  for each N
# ==============================================================================
fig, axes = plt.subplots(2, 2, figsize=(14, 10), sharey=False)
fig.suptitle("ACF-SMP Cost Improvement over Random Placement\nScenario 1 (Fixed) vs Scenario 2 (Variable)",
             fontsize=14, fontweight='bold', y=1.02)

for ax, N in zip(axes.flat, N_VALUES):
    s1 = [results["S1"][N][k]["improve"] for k in K_VALUES]
    s2 = [results["S2"][N][k]["improve"] for k in K_VALUES]
    x  = np.arange(len(K_VALUES)); w = 0.32

    bars1 = ax.bar(x - w/2, s1, w, label=S1_LABEL, color=S1_COLOR,
                   edgecolor='black', linewidth=0.7, alpha=0.88)
    bars2 = ax.bar(x + w/2, s2, w, label=S2_LABEL, color=S2_COLOR,
                   edgecolor='black', linewidth=0.7, alpha=0.88)

    for bar in bars1:
        ax.text(bar.get_x()+bar.get_width()/2,
                bar.get_height() + 0.3 if bar.get_height() > 0 else bar.get_height() - 1.5,
                f"{bar.get_height():.1f}%", ha='center', va='bottom',
                fontsize=7.5, fontweight='bold', color=S1_COLOR)
    for bar in bars2:
        ax.text(bar.get_x()+bar.get_width()/2,
                bar.get_height() + 0.3 if bar.get_height() > 0 else bar.get_height() - 1.5,
                f"{bar.get_height():.1f}%", ha='center', va='bottom',
                fontsize=7.5, fontweight='bold', color=S2_COLOR)

    ax.axhline(0, color='black', linewidth=0.8, linestyle='--')
    ax.set_title(f"N = {N} nodes", fontsize=11, fontweight='bold')
    ax.set_xticks(x); ax.set_xticklabels([f"k={k}" for k in K_VALUES])
    ax.set_ylabel("Improvement (%)")
    ax.set_xlabel("Student Models (k)")
    ax.legend(fontsize=7.5, loc='upper right')
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)

plt.tight_layout()
plt.savefig("compare_cost_improvement.png", dpi=150, bbox_inches='tight')
plt.close()
print("\n  Saved -> compare_cost_improvement.png")

# ==============================================================================
#  Graph 2  : Priority Wait Time — S1 vs S2  (2×2 per N, Diamond vs Free)
# ==============================================================================
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle("Avg Wait Time: Diamond (P1) vs Free (P5)\nScenario 1 vs Scenario 2 across Network Sizes",
             fontsize=14, fontweight='bold', y=1.02)

for ax, N in zip(axes.flat, N_VALUES):
    s1_d = [results["S1"][N][k]["waits"]["Diamond"] for k in K_VALUES]
    s1_f = [results["S1"][N][k]["waits"]["Free"]    for k in K_VALUES]
    s2_d = [results["S2"][N][k]["waits"]["Diamond"] for k in K_VALUES]
    s2_f = [results["S2"][N][k]["waits"]["Free"]    for k in K_VALUES]

    ax.plot(K_VALUES, s1_d, color=S1_COLOR, marker='D', lw=2.2, ms=8, ls='-',
            label=f"S1 Diamond (P1)")
    ax.plot(K_VALUES, s1_f, color=S1_COLOR, marker='v', lw=2.2, ms=8, ls='--',
            label=f"S1 Free (P5)")
    ax.plot(K_VALUES, s2_d, color=S2_COLOR, marker='D', lw=2.2, ms=8, ls='-',
            label=f"S2 Diamond (P1)")
    ax.plot(K_VALUES, s2_f, color=S2_COLOR, marker='v', lw=2.2, ms=8, ls='--',
            label=f"S2 Free (P5)")

    # Shade the gap between Diamond and Free for S1
    ax.fill_between(K_VALUES, s1_d, s1_f, alpha=0.07, color=S1_COLOR)
    ax.fill_between(K_VALUES, s2_d, s2_f, alpha=0.07, color=S2_COLOR)

    ax.set_title(f"N = {N} nodes", fontsize=11, fontweight='bold')
    ax.set_xlabel("Student Models (k)"); ax.set_ylabel("Avg Wait Time (s)")
    ax.set_xticks(K_VALUES)
    ax.legend(fontsize=7.5, loc='upper right')
    ax.grid(True, linestyle='--', alpha=0.4)
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)

plt.tight_layout()
plt.savefig("compare_priority_wait.png", dpi=150, bbox_inches='tight')
plt.close()
print("  Saved -> compare_priority_wait.png")

# ==============================================================================
#  Graph 3  : All 5 Tiers — S1 vs S2 side by side (for N=20 and N=80)
# ==============================================================================
for N in [20, 80]:
    fig, axes = plt.subplots(1, 2, figsize=(16, 6), sharey=True)
    fig.suptitle(f"All 5 Tier Wait Times — Scenario 1 vs Scenario 2  (N={N})",
                 fontsize=13, fontweight='bold')

    for ax, (label, run_res, title, col) in zip(axes, [
        ("S1", results["S1"][N], f"Scenario 1 — Fixed 20 req/node", S1_COLOR),
        ("S2", results["S2"][N], f"Scenario 2 — Variable {REQ_MIN}–{REQ_MAX} req/node", S2_COLOR),
    ]):
        for tier in SUBSCRIPTION_ORDER:
            waits = [run_res[k]["waits"][tier] for k in K_VALUES]
            ax.plot(K_VALUES, waits, color=TIER_COLORS[tier],
                    marker=TIER_MARKERS[tier], linewidth=2.2, markersize=8,
                    label=f"{tier} (P{PRIORITY_MAP[tier]['priority_level']})")
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("Student Models (k)"); ax.set_ylabel("Avg Wait Time (s)")
        ax.set_xticks(K_VALUES)
        ax.legend(title="Tier", fontsize=8, title_fontsize=8)
        ax.grid(True, linestyle='--', alpha=0.4)
        ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)

    plt.tight_layout()
    fname = f"compare_all_tiers_N{N}.png"
    plt.savefig(fname, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved -> {fname}")

# ==============================================================================
#  Graph 4  : ACF-SMP Cost vs k — All N, S1 and S2 on same axes
# ==============================================================================
fig, axes = plt.subplots(1, 2, figsize=(16, 6))
fig.suptitle("ACF-SMP Cost vs Number of Students (k)\nAll Network Sizes",
             fontsize=13, fontweight='bold')

N_COLORS = {20: "#8e44ad", 40: "#16a085", 60: "#d35400", 80: "#2c3e50"}
for ax, (sc_label, sc_name) in zip(axes, [("S1","Scenario 1 (Fixed)"),("S2","Scenario 2 (Variable)")]):
    for N in N_VALUES:
        acf_costs = [results[sc_label][N][k]["acf"] for k in K_VALUES]
        rnd_costs = [results[sc_label][N][k]["rnd"] for k in K_VALUES]
        ax.plot(K_VALUES, acf_costs, color=N_COLORS[N], marker='o', lw=2.2, ms=8,
                ls='-',  label=f"N={N} ACF-SMP")
        ax.plot(K_VALUES, rnd_costs, color=N_COLORS[N], marker='x', lw=1.5, ms=8,
                ls='--', label=f"N={N} Random")
    ax.set_title(sc_name, fontsize=11, fontweight='bold')
    ax.set_xlabel("Student Models (k)"); ax.set_ylabel("Avg Expected Access Cost")
    ax.set_xticks(K_VALUES)
    ax.legend(fontsize=7.5, ncol=2)
    ax.grid(True, linestyle='--', alpha=0.4)
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)

plt.tight_layout()
plt.savefig("compare_acf_cost_all_N.png", dpi=150, bbox_inches='tight')
plt.close()
print("  Saved -> compare_acf_cost_all_N.png")

# ==============================================================================
#  Print Final Summary
# ==============================================================================
print(f"\n{'='*70}")
print("  FINAL SUMMARY — Scenario 1 vs Scenario 2")
print(f"{'='*70}")
print(f"\n  {'N':<5} {'k':<5} {'S1 Improv':>10} {'S2 Improv':>10} "
      f"{'S1 D-wait':>11} {'S2 D-wait':>11} {'S1 F-wait':>11} {'S2 F-wait':>11}")
print(f"  {'─'*78}")
for N in N_VALUES:
    first = True
    for k in K_VALUES:
        r1, r2 = results["S1"][N][k], results["S2"][N][k]
        n_str  = str(N) if first else ""; first = False
        better_imp  = "S1" if r1["improve"] > r2["improve"] else "S2"
        better_dwait= "S1" if r1["waits"]["Diamond"] < r2["waits"]["Diamond"] else "S2"
        print(f"  {n_str:<5} {k:<5} {r1['improve']:>+9.1f}% {r2['improve']:>+9.1f}%  "
              f"  {r1['waits']['Diamond']:>9.4f}s {r2['waits']['Diamond']:>9.4f}s  "
              f"  {r1['waits']['Free']:>9.4f}s {r2['waits']['Free']:>9.4f}s")
    print(f"  {'─'*78}")

print(f"\n  Saved Graphs:")
print("    compare_cost_improvement.png   ← S1 vs S2 cost improvement bar chart")
print("    compare_priority_wait.png      ← Diamond vs Free wait (all N)")
print("    compare_all_tiers_N20.png      ← All 5 tiers S1 vs S2 (N=20)")
print("    compare_all_tiers_N80.png      ← All 5 tiers S1 vs S2 (N=80)")
print("    compare_acf_cost_all_N.png     ← ACF-SMP vs Random cost (all N)")
print(f"\n{'='*70}\n")
