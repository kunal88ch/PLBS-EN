"""
Scenario 2 Sweep: Variable Requests per Node (Priority-Balanced)
=================================================================
Each node sends a VARIABLE number of requests (REQ_MIN–REQ_MAX), distributed
as evenly as possible across all 5 subscription tiers.

  Extra requests (remainder) go to higher-priority tiers first:
    e.g. 12 requests → Diamond:3, Platinum:3, Gold:2, Silver:2, Free:2
         15 requests → Diamond:3, Platinum:3, Gold:3, Silver:3, Free:3

ACF-SMP placement uses priority-weighted node demand
  node_weight[n] = Σ (priority_weight × tier_count_at_node_n)

Sweeps N = 20, 40, 60, 80 nodes and k = 3, 6, 9, 12 student models.

Runs NUM_ITERATIONS = 5 independent network topologies per (N, k).
Requests are kept FIXED across all iterations (same variable range per node).

For each N and each iteration, produces:
  1. COST bar chart  : PLBS-EN vs R-SMP expected cost vs k
                       -> scenario2_cost_N{N}_iter{I}.png
  2. PRIORITY chart  : Avg wait time for all 5 tiers vs k (line chart)
                       -> scenario2_priority_N{N}_iter{I}.png

After all iterations, produces AVERAGED graphs:
  1. scenario2_cost_N{N}_avg.png
  2. scenario2_priority_N{N}_avg.png
"""

import os, random
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import defaultdict

from priority_scheduler import Request, PriorityScheduler
from network_env import EdgeNetwork
from algorithms import ModelPlacement
import networkx as nx

# ── Config ────────────────────────────────────────────────────────────────────
DATASET_PATH    = os.path.join(os.path.dirname(__file__), "archive", "insurance.csv")
ALPHA           = 0.8
REQ_MIN         = 10
REQ_MAX         = 15
N_VALUES        = [20, 40, 60, 80]
K_VALUES        = [3, 6, 9, 12]
NUM_ITERATIONS  = 5           # Number of different network topologies
BASE_SEED       = 42
# ──────────────────────────────────────────────────────────────────────────────

SUBSCRIPTION_ORDER = ["Diamond", "Platinum", "Gold", "Silver", "Free"]
PRIORITY_MAP = {
    "Diamond":  {"priority_level": 1, "priority_name": "CRITICAL",    "weight": 5},
    "Platinum": {"priority_level": 2, "priority_name": "ULTRA_HIGH",  "weight": 4},
    "Gold":     {"priority_level": 3, "priority_name": "HIGH",        "weight": 3},
    "Silver":   {"priority_level": 4, "priority_name": "MEDIUM",      "weight": 2},
    "Free":     {"priority_level": 5, "priority_name": "LOW",         "weight": 1},
}
TIER_COLORS = {
    "Diamond": "#c0392b", "Platinum": "#e67e22",
    "Gold":    "#f39c12", "Silver":   "#27ae60", "Free": "#2980b9",
}
TIER_MARKERS = {
    "Diamond": "D", "Platinum": "^",
    "Gold":    "s", "Silver":   "o", "Free": "v",
}
TIER_HATCHES = {
    "Diamond": "///", "Platinum": "\\\\\\",
    "Gold":    "xx", "Silver":   "O", "Free": "++",
}
TIER_LINESTYLES = {
    "Diamond": "-", "Platinum": "--",
    "Gold":    "-.", "Silver":   ":", "Free": (0, (3, 1, 1, 1)),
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

def distribute_evenly(total, n_tiers=5):
    """
    Split `total` requests as evenly as possible across `n_tiers` tiers.
    Remainder goes to higher-priority tiers (index 0 = Diamond first).
    e.g. distribute_evenly(12, 5) = [3, 3, 2, 2, 2]
         distribute_evenly(15, 5) = [3, 3, 3, 3, 3]
    """
    base      = total // n_tiers
    remainder = total % n_tiers
    return [base + 1 if i < remainder else base for i in range(n_tiers)]

# ── Load dataset once ──────────────────────────────────────────────────────────
print("Loading dataset...")
raw_df = pd.read_csv(DATASET_PATH)
raw_df["subscription"]   = raw_df.apply(assign_subscription, axis=1)
raw_df["priority_level"] = raw_df["subscription"].map(lambda s: PRIORITY_MAP[s]["priority_level"])
raw_df["weight"]         = raw_df["subscription"].map(lambda s: PRIORITY_MAP[s]["weight"])
raw_df["query_kb"]       = (raw_df["charges"] / 500).clip(1, 500).round().astype(int)

# Build per-tier user pools (shared across all runs)
tier_pool = {tier: raw_df[raw_df["subscription"] == tier].to_dict("records")
             for tier in SUBSCRIPTION_ORDER}
print(f"  Tier pools: { {t: len(tier_pool[t]) for t in SUBSCRIPTION_ORDER} }")
print(f"  Variable requests: {REQ_MIN}–{REQ_MAX} per node, split evenly across tiers\n")


def run_one(N, k, network_seed):
    """
    Run one (N, k) combination for Scenario 2 with a specific network topology.
    The network_seed controls the random graph generation.
    Requests are variable (REQ_MIN–REQ_MAX) but determined by the same seed.
    Returns: (acf_cost, rnd_cost, tier_waits_dict)
    """
    random.seed(network_seed)
    np.random.seed(network_seed)

    # ── Variable request counts per node ──────────────────────────────────────
    node_req_count = {n: random.randint(REQ_MIN, REQ_MAX) for n in range(N)}

    # Per-node tier distribution (evenly spread, extras to higher-priority tiers)
    node_tier_counts = {}
    for n, total in node_req_count.items():
        counts = distribute_evenly(total, len(SUBSCRIPTION_ORDER))
        node_tier_counts[n] = dict(zip(SUBSCRIPTION_ORDER, counts))

    # ── Priority-weighted node demand ─────────────────────────────────────────
    node_weights = {
        n: sum(PRIORITY_MAP[t]["weight"] * node_tier_counts[n][t]
               for t in SUBSCRIPTION_ORDER)
        for n in range(N)
    }

    # Mesh topology: higher connectivity probability for true mesh-like behaviour
    connectivity_prob = min(0.5, 12.0 / N)
    net          = EdgeNetwork(num_nodes=N, connectivity_prob=connectivity_prob)
    teacher_node = random.randint(0, N - 1)
    placement    = ModelPlacement(net)

    # ── ACF-SMP placement ──────────────────────────────────────────────────────
    student_nodes_acf, acf_cost = placement.run_acf_smp(
        k, teacher_node, ALPHA, request_weights=node_weights
    )
    # ── Random placement (for cost comparison only) ────────────────────────────
    _, rnd_cost = placement.run_random(
        k, teacher_node, rate=ALPHA, request_weights=node_weights
    )

    # ── Map every node to nearest ACF-SMP student model ───────────────────────
    G = net.graph

    def nearest_student(nid):
        best, bd = teacher_node, float("inf")
        for s in student_nodes_acf:
            try:
                d = nx.shortest_path_length(G, nid, s, weight="weight")
                if d < bd: bd, best = d, s
            except: pass
        return best

    node_to_model = {n: nearest_student(n) for n in range(N)}

    # ── Priority queue: variable tier counts per node ──────────────────────────
    all_model_nodes = list(student_nodes_acf) + [teacher_node]
    schedulers      = {n: PriorityScheduler(n) for n in all_model_nodes}

    arrival = 0.0
    for node_id in range(N):
        target  = node_to_model[node_id]
        req_idx = 0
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
                    arrival_time   = arrival + req_idx * 0.05,
                ))
                req_idx += 1
        arrival += 0.01

    for sched in schedulers.values():
        sched.process_all()

    # ── Aggregate wait times per tier ─────────────────────────────────────────
    agg = defaultdict(lambda: {"count": 0, "wait": 0.0})
    for sched in schedulers.values():
        for tier, s in sched.get_stats().items():
            agg[tier]["count"] += s["count"]
            agg[tier]["wait"]  += s["avg_wait_sec"] * s["count"]

    tier_waits = {
        sub: (agg[sub]["wait"] / agg[sub]["count"]
              if sub in agg and agg[sub]["count"] > 0 else 0.0)
        for sub in SUBSCRIPTION_ORDER
    }

    return acf_cost, rnd_cost, tier_waits


def plot_cost_bar(K_VALUES, acf_costs, rnd_costs, title_suffix, fname, N):
    """Plot cost bar chart comparing PLBS-EN vs R-SMP with distinct hatch textures."""
    fig, ax = plt.subplots(figsize=(10, 6))
    x     = np.arange(len(K_VALUES))
    width = 0.35
    
    bars_acf = ax.bar(x - width/2, acf_costs, width,
                      label='PLBS-EN (Proposed)', color='#e74c3c',
                      edgecolor='black', linewidth=1.5, hatch='O')
    bars_rnd = ax.bar(x + width/2, rnd_costs, width,
                      label='R-SMP (Random)',     color='#3498db',
                      edgecolor='black', linewidth=1.5, hatch='++')

    for bar in bars_acf:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + bar.get_height()*0.02,
                f'{bar.get_height():.0f}', ha='center', va='bottom',
                fontsize=8, fontweight='bold', color='#c0392b')
    for bar in bars_rnd:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + bar.get_height()*0.02,
                f'{bar.get_height():.0f}', ha='center', va='bottom',
                fontsize=8, fontweight='bold', color='#2980b9')

    for i, (acf_v, rnd_v) in enumerate(zip(acf_costs, rnd_costs)):
        improv = ((rnd_v - acf_v) / rnd_v) * 100
        ax.annotate(f'-{improv:.1f}%', xy=(x[i], max(acf_v, rnd_v) * 1.06),
                    ha='center', fontsize=9, color='#27ae60', fontweight='bold')

    ax.set_title(
        f"Scenario 2: PLBS-EN vs Random Placement Cost\n"
        f"(N={N} nodes, Variable {REQ_MIN}–{REQ_MAX} req/node, {title_suffix})",
        fontsize=13, fontweight='bold'
    )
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


def plot_priority_bar(K_VALUES, tier_waits_by_k, title_suffix, fname, N):
    """Plot priority wait time per tier vs k as a grouped bar chart with hatches."""
    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(K_VALUES))
    width = 0.15
    offsets = [-2*width, -width, 0, width, 2*width]

    for i, sub in enumerate(SUBSCRIPTION_ORDER):
        ax.bar(x + offsets[i], tier_waits_by_k[sub], width,
               label=f"{sub} ({PRIORITY_MAP[sub]['priority_name']})",
               color=TIER_COLORS[sub], edgecolor='black',
               linewidth=1.2, hatch=TIER_HATCHES[sub])

    ax.set_title(
        f"Scenario 2: Avg Wait Time by Subscription Tier vs k\n"
        f"(N={N} nodes, Variable {REQ_MIN}–{REQ_MAX} req/node, {title_suffix})",
        fontsize=13, fontweight='bold'
    )
    ax.set_xlabel("Number of Student Models (k)", fontsize=11)
    ax.set_ylabel("Average Wait Time (seconds)", fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels([f"k={k}" for k in K_VALUES])
    ax.legend(title="Subscription Tier", fontsize=9, title_fontsize=9, loc='upper right')
    ax.grid(axis='y', linestyle='--', alpha=0.5)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    plt.savefig(fname, dpi=150, bbox_inches='tight')
    plt.close()


# ── Main Sweep ────────────────────────────────────────────────────────────────
print("=" * 80)
print(f"  Scenario 2 Sweep: Variable {REQ_MIN}–{REQ_MAX} Req/Node | Priority-Balanced")
print(f"  N = {N_VALUES},  k = {K_VALUES},  iterations = {NUM_ITERATIONS}")
print("=" * 80)

for N in N_VALUES:
    print(f"\n{'='*80}")
    print(f"  N = {N} nodes")
    print(f"{'='*80}")

    # Storage for averaging across iterations
    all_iter_acf = []
    all_iter_rnd = []
    all_iter_tier_waits = []

    for iteration in range(1, NUM_ITERATIONS + 1):
        # Each iteration gets a unique seed → unique network graph
        iter_seed = BASE_SEED + (N * 1000) + (iteration * 100)

        print(f"\n  ── Iteration {iteration}/{NUM_ITERATIONS} (seed={iter_seed}) ──")
        print(f"  {'k':<5} {'PLBS-EN':<12} {'R-SMP':<12} {'Improv':<10} | "
              f"Diamond    Platinum   Gold       Silver     Free")
        print(f"  {'-'*95}")

        acf_costs_by_k  = []
        rnd_costs_by_k  = []
        tier_waits_by_k = {sub: [] for sub in SUBSCRIPTION_ORDER}

        for k in K_VALUES:
            acf_c, rnd_c, tw = run_one(N, k, network_seed=iter_seed)

            acf_costs_by_k.append(acf_c)
            rnd_costs_by_k.append(rnd_c)
            for sub in SUBSCRIPTION_ORDER:
                tier_waits_by_k[sub].append(tw[sub])

            improv = ((rnd_c - acf_c) / rnd_c) * 100
            waits_str = "   ".join([f"{tw[s]:.3f}s" for s in SUBSCRIPTION_ORDER])
            print(f"  k={k:<3} {acf_c:<12.2f} {rnd_c:<12.2f} {improv:+.1f}%    | {waits_str}")

        # Save per-iteration graphs
        cost_fname = os.path.join(os.path.dirname(__file__), "images",
                                  f"scenario2_cost_N{N}_iter{iteration}.png")
        plot_cost_bar(K_VALUES, acf_costs_by_k, rnd_costs_by_k,
                       f"Iteration {iteration}", cost_fname, N)
        print(f"  Saved -> scenario2_cost_N{N}_iter{iteration}.png")

        prio_fname = os.path.join(os.path.dirname(__file__), "images",
                                  f"scenario2_priority_N{N}_iter{iteration}.png")
        plot_priority_bar(K_VALUES, tier_waits_by_k,
                           f"Iteration {iteration}", prio_fname, N)
        print(f"  Saved -> scenario2_priority_N{N}_iter{iteration}.png")

        # Store for averaging
        all_iter_acf.append(acf_costs_by_k)
        all_iter_rnd.append(rnd_costs_by_k)
        all_iter_tier_waits.append(tier_waits_by_k)

    # ── Compute Averaged Results Across All Iterations ────────────────────────
    print(f"\n  ── AVERAGED Results (across {NUM_ITERATIONS} iterations) ──")
    print(f"  {'k':<5} {'PLBS-EN':<12} {'R-SMP':<12} {'Improv':<10} | "
          f"Diamond    Platinum   Gold       Silver     Free")
    print(f"  {'-'*95}")

    avg_acf_costs = np.mean(all_iter_acf, axis=0).tolist()
    avg_rnd_costs = np.mean(all_iter_rnd, axis=0).tolist()
    avg_tier_waits = {sub: [] for sub in SUBSCRIPTION_ORDER}

    for k_idx, k in enumerate(K_VALUES):
        for sub in SUBSCRIPTION_ORDER:
            vals = [all_iter_tier_waits[it][sub][k_idx] for it in range(NUM_ITERATIONS)]
            avg_tier_waits[sub].append(np.mean(vals))

        avg_acf = avg_acf_costs[k_idx]
        avg_rnd = avg_rnd_costs[k_idx]
        improv  = ((avg_rnd - avg_acf) / avg_rnd) * 100

        waits_str = "   ".join([f"{avg_tier_waits[s][-1]:.3f}s" for s in SUBSCRIPTION_ORDER])
        print(f"  k={k:<3} {avg_acf:<12.2f} {avg_rnd:<12.2f} {improv:+.1f}%    | {waits_str}")

    # Save averaged graphs
    avg_cost_fname = os.path.join(os.path.dirname(__file__), "images",
                                  f"scenario2_cost_N{N}_avg.png")
    plot_cost_bar(K_VALUES, avg_acf_costs, avg_rnd_costs,
                  f"Average of {NUM_ITERATIONS} iterations", avg_cost_fname, N)
    print(f"  Saved -> scenario2_cost_N{N}_avg.png")

    avg_prio_fname = os.path.join(os.path.dirname(__file__), "images",
                                  f"scenario2_priority_N{N}_avg.png")
    plot_priority_bar(K_VALUES, avg_tier_waits,
                       f"Average of {NUM_ITERATIONS} iterations", avg_prio_fname, N)
    print(f"  Saved -> scenario2_priority_N{N}_avg.png")

print("\n" + "=" * 80)
print("  All Scenario 2 graphs saved:")
for N in N_VALUES:
    for it in range(1, NUM_ITERATIONS + 1):
        print(f"    scenario2_cost_N{N}_iter{it}.png     (cost, iteration {it})")
        print(f"    scenario2_priority_N{N}_iter{it}.png (priority, iteration {it})")
    print(f"    scenario2_cost_N{N}_avg.png          (cost, averaged)")
    print(f"    scenario2_priority_N{N}_avg.png      (priority, averaged)")
print("=" * 80)
