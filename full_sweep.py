"""
Full Sweep: Both Scenarios x Both Weight Types
================================================
4 combinations:
  S1-EQ  : Scenario 1 (Fixed 20 req/node)  + Equal Weights
  S1-SUB : Scenario 1 (Fixed 20 req/node)  + Subscription Weights
  S2-EQ  : Scenario 2 (Variable 10-15/node) + Equal Weights
  S2-SUB : Scenario 2 (Variable 10-15/node) + Subscription Weights

For each combination x each N in [20,40,60,80]:
  - Cost bar chart  : ACF-SMP vs R-SMP (grouped bars + improvement %)
  - Priority chart  : Avg wait time for all 5 tiers vs k

Graph naming:
  s1_eq_cost_N{N}.png        s1_eq_priority_N{N}.png
  s1_sub_cost_N{N}.png       s1_sub_priority_N{N}.png
  s2_eq_cost_N{N}.png        s2_eq_priority_N{N}.png
  s2_sub_cost_N{N}.png       s2_sub_priority_N{N}.png
"""

import os, random
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import defaultdict
import networkx as nx

from priority_scheduler import Request, PriorityScheduler
from network_env import EdgeNetwork
from algorithms import ModelPlacement

# ── Config ────────────────────────────────────────────────────────────────────
DATASET_PATH   = os.path.join(os.path.dirname(__file__), "archive", "insurance.csv")
ALPHA          = 0.8
N_VALUES       = [20, 40, 60, 80]
K_VALUES       = [3, 6, 9, 12]
RANDOM_SEED    = 42
RUNS_PER_COMBO = 3
REQ_MIN, REQ_MAX = 10, 15   # Scenario 2 range
FIXED_REQ        = 20        # Scenario 1 fixed
# ──────────────────────────────────────────────────────────────────────────────

SUBSCRIPTION_ORDER = ["Diamond", "Platinum", "Gold", "Silver", "Free"]
PRIORITY_MAP = {
    "Diamond":  {"priority_level": 1, "priority_name": "CRITICAL",   "weight": 5},
    "Platinum": {"priority_level": 2, "priority_name": "ULTRA_HIGH", "weight": 4},
    "Gold":     {"priority_level": 3, "priority_name": "HIGH",       "weight": 3},
    "Silver":   {"priority_level": 4, "priority_name": "MEDIUM",     "weight": 2},
    "Free":     {"priority_level": 5, "priority_name": "LOW",        "weight": 1},
}
TIER_COLORS   = {
    "Diamond": "#c0392b", "Platinum": "#e67e22",
    "Gold": "#f39c12", "Silver": "#27ae60", "Free": "#2980b9",
}
TIER_MARKERS  = {
    "Diamond": "D", "Platinum": "^", "Gold": "s", "Silver": "o", "Free": "v",
}

def assign_subscription(row):
    age, bmi, smoker, charge = row["age"], row["bmi"], row["smoker"] == "yes", row["charges"]
    if smoker and age >= 50 and bmi >= 30: return "Diamond"
    if charge > 40000:                      return "Diamond"
    if smoker or age >= 55:                 return "Platinum"
    if charge > 20000:                      return "Platinum"
    if bmi >= 30 and age >= 40:            return "Gold"
    if charge > 10000:                      return "Gold"
    if age >= 30:                           return "Silver"
    return "Free"

# ── Load dataset ──────────────────────────────────────────────────────────────
print("Loading dataset...")
raw_df = pd.read_csv(DATASET_PATH)
raw_df["subscription"]   = raw_df.apply(assign_subscription, axis=1)
raw_df["priority_level"] = raw_df["subscription"].map(lambda s: PRIORITY_MAP[s]["priority_level"])
raw_df["sub_weight"]     = raw_df["subscription"].map(lambda s: PRIORITY_MAP[s]["weight"])
raw_df["query_kb"]       = (raw_df["charges"] / 500).clip(1, 500).round().astype(int)


def run_one(N, k, seed, scenario, weight_type):
    """
    scenario    : 1 = fixed 20 req/node,  2 = variable 10-15 req/node
    weight_type : 'equal' or 'subscription'
    Returns: (acf_cost, rnd_cost, tier_waits_dict)
    """
    random.seed(seed)
    np.random.seed(seed)

    df        = raw_df.copy()
    df["node_id"] = np.random.randint(0, N, size=len(df))

    net          = EdgeNetwork(num_nodes=N, connectivity_prob=min(0.4, 8.0/N))
    teacher_node = random.randint(0, N - 1)

    # ── Requests per node ──────────────────────────────────────────────────
    if scenario == 1:
        node_req = {n: FIXED_REQ for n in range(N)}
    else:
        node_req = {n: random.randint(REQ_MIN, REQ_MAX) for n in range(N)}

    # ── Placement weights ──────────────────────────────────────────────────
    if weight_type == "equal":
        node_weights = {n: node_req[n] for n in range(N)}
    else:  # subscription-based
        node_weights = {}
        for n in range(N):
            users_on_node = df[df["node_id"] == n]
            sub_sum = users_on_node["sub_weight"].sum() if len(users_on_node) > 0 else 1
            node_weights[n] = sub_sum * node_req[n]

    # ── ACF-SMP & Random placement ─────────────────────────────────────────
    placement = ModelPlacement(net)
    student_nodes_acf, acf_cost = placement.run_acf_smp(
        k, teacher_node, ALPHA, request_weights=node_weights
    )
    _, rnd_cost = placement.run_random(
        k, teacher_node, rate=ALPHA, request_weights=node_weights
    )

    # ── Route users to nearest ACF-SMP student model ───────────────────────
    G = net.graph

    def nearest_student(nid):
        best, bd = teacher_node, float("inf")
        for s in student_nodes_acf:
            try:
                d = nx.shortest_path_length(G, nid, s, weight="weight")
                if d < bd: bd, best = d, s
            except: pass
        return best

    df["assigned_model"] = df["node_id"].apply(nearest_student)

    # ── Priority queue simulation ──────────────────────────────────────────
    all_nodes  = list(student_nodes_acf) + [teacher_node]
    schedulers = {n: PriorityScheduler(n) for n in all_nodes}

    arrival = 0.0
    for node_id in range(N):
        node_users = df[df["node_id"] == node_id]
        if len(node_users) == 0:
            continue
        num_req     = node_req[node_id]
        users_cycle = node_users.to_dict("records")
        for r in range(num_req):
            user   = users_cycle[r % len(users_cycle)]
            target = int(user["assigned_model"])
            schedulers[target].enqueue(Request(
                device_id      = f"N{node_id}-R{r}",
                device_type    = "HealthQuery",
                subscription   = user["subscription"],
                priority_level = int(user["priority_level"]),
                weight         = int(user["sub_weight"]),
                node_id        = node_id,
                data_size_kb   = int(user["query_kb"]),
                arrival_time   = arrival + r * 0.05,
            ))
        arrival += 0.01

    for sched in schedulers.values():
        sched.process_all()

    agg = defaultdict(lambda: {"count": 0, "wait": 0.0})
    for sched in schedulers.values():
        for tier, s in sched.get_stats().items():
            agg[tier]["count"] += s["count"]
            agg[tier]["wait"]  += s["avg_wait_sec"] * s["count"]

    tier_waits = {
        sub: (agg[sub]["wait"] / agg[sub]["count"]) if agg[sub]["count"] > 0 else 0.0
        for sub in SUBSCRIPTION_ORDER
    }
    return acf_cost, rnd_cost, tier_waits


def save_cost_bar(N, acf_by_k, rnd_by_k, title, fname):
    fig, ax = plt.subplots(figsize=(10, 6))
    x, w = np.arange(len(K_VALUES)), 0.35
    b1 = ax.bar(x - w/2, acf_by_k, w, label='ACF-SMP (Proposed)',
                color='#e74c3c', edgecolor='black', linewidth=0.7)
    b2 = ax.bar(x + w/2, rnd_by_k, w, label='R-SMP (Random)',
                color='#3498db', edgecolor='black', linewidth=0.7)

    for bar in b1:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(acf_by_k)*0.01,
                f'{bar.get_height():.0f}', ha='center', fontsize=8,
                fontweight='bold', color='#c0392b')
    for bar in b2:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(rnd_by_k)*0.01,
                f'{bar.get_height():.0f}', ha='center', fontsize=8,
                fontweight='bold', color='#2980b9')

    for i, (a, r) in enumerate(zip(acf_by_k, rnd_by_k)):
        if r > 0:
            improv = ((r - a) / r) * 100
            color  = '#27ae60' if a <= r else '#e74c3c'
            sign   = '-' if a <= r else '+'
            ax.annotate(f'{sign}{abs(improv):.1f}%',
                        xy=(x[i], max(a, r) + max(acf_by_k)*0.04),
                        ha='center', fontsize=9, color=color, fontweight='bold')

    ax.set_title(title, fontsize=13, fontweight='bold')
    ax.set_xlabel("Number of Student Models (k)", fontsize=11)
    ax.set_ylabel("Expected Access Cost", fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels([f"k={k}" for k in K_VALUES])
    ax.legend(fontsize=10)
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    plt.savefig(fname, dpi=150, bbox_inches='tight')
    plt.close()


def save_priority_line(N, tier_waits_by_k, title, fname):
    fig, ax = plt.subplots(figsize=(9, 5))
    for sub in SUBSCRIPTION_ORDER:
        ax.plot(K_VALUES, tier_waits_by_k[sub],
                color=TIER_COLORS[sub], marker=TIER_MARKERS[sub],
                linewidth=2.2, markersize=8,
                label=f"{sub} ({PRIORITY_MAP[sub]['priority_name']})")
    ax.set_title(title, fontsize=13, fontweight='bold')
    ax.set_xlabel("Number of Student Models (k)", fontsize=11)
    ax.set_ylabel("Average Wait Time (seconds)", fontsize=11)
    ax.set_xticks(K_VALUES)
    ax.legend(title="Subscription Tier", fontsize=9, title_fontsize=9, loc='upper right')
    ax.grid(True, linestyle='--', alpha=0.5)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    plt.savefig(fname, dpi=150, bbox_inches='tight')
    plt.close()


# ── Scenarios to run ──────────────────────────────────────────────────────────
COMBOS = [
    (1, "equal",        "s1_eq",  "Scenario 1 (Fixed 20 req/node) + Equal Weights"),
    (1, "subscription", "s1_sub", "Scenario 1 (Fixed 20 req/node) + Subscription Weights"),
    (2, "equal",        "s2_eq",  "Scenario 2 (Variable 10-15/node) + Equal Weights"),
    (2, "subscription", "s2_sub", "Scenario 2 (Variable 10-15/node) + Subscription Weights"),
]

all_saved = []

for (scenario, wt, prefix, label) in COMBOS:
    print(f"\n{'='*65}")
    print(f"  {label}")
    print(f"{'='*65}")

    for N in N_VALUES:
        print(f"\n  --- N = {N} nodes ---")
        print(f"  {'k':<5} {'ACF-SMP':<12} {'R-SMP':<12} {'Improv':<9} | "
              "Diamond   Plat   Gold   Silver  Free")
        print(f"  {'-'*80}")

        acf_costs, rnd_costs  = [], []
        tier_waits_by_k = {s: [] for s in SUBSCRIPTION_ORDER}

        for k in K_VALUES:
            r_acf, r_rnd, r_tw = [], [], {s: [] for s in SUBSCRIPTION_ORDER}
            for run in range(RUNS_PER_COMBO):
                a, r, tw = run_one(N, k, RANDOM_SEED + run, scenario, wt)
                r_acf.append(a)
                r_rnd.append(r)
                for s in SUBSCRIPTION_ORDER:
                    r_tw[s].append(tw[s])

            avg_a = np.mean(r_acf)
            avg_r = np.mean(r_rnd)
            improv = ((avg_r - avg_a) / avg_r) * 100 if avg_r > 0 else 0

            acf_costs.append(avg_a)
            rnd_costs.append(avg_r)
            for s in SUBSCRIPTION_ORDER:
                tier_waits_by_k[s].append(np.mean(r_tw[s]))

            wts = " ".join([f"{tier_waits_by_k[s][-1]:.2f}s" for s in SUBSCRIPTION_ORDER])
            sign = "-" if avg_a <= avg_r else "+"
            print(f"  k={k:<3} {avg_a:<12.1f} {avg_r:<12.1f} {sign}{abs(improv):.1f}%   | {wts}")

        # Cost bar chart
        cost_title = (f"{label}\nACF-SMP vs R-SMP Cost (N={N})")
        cost_file  = os.path.join(os.path.dirname(__file__), f"{prefix}_cost_N{N}.png")
        save_cost_bar(N, acf_costs, rnd_costs, cost_title, cost_file)
        print(f"  Saved -> {prefix}_cost_N{N}.png")

        # Priority line chart
        prio_title = (f"{label}\nAvg Wait Time by Tier (N={N})")
        prio_file  = os.path.join(os.path.dirname(__file__), f"{prefix}_priority_N{N}.png")
        save_priority_line(N, tier_waits_by_k, prio_title, prio_file)
        print(f"  Saved -> {prefix}_priority_N{N}.png")

        all_saved += [f"{prefix}_cost_N{N}.png", f"{prefix}_priority_N{N}.png"]

print(f"\n{'='*65}")
print(f"  All {len(all_saved)} graphs saved:")
for f in all_saved:
    print(f"    {f}")
print(f"{'='*65}")
