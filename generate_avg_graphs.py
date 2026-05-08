"""
generate_avg_graphs.py
======================
Generates 4 average/summary graphs across all N values and saves
them to the images/ folder:

  1. images/scenario1_avg_cost.png     — Avg cost bar chart (S1, all N averaged)
  2. images/scenario1_avg_priority.png — Avg wait-time per tier (S1, all N averaged)
  3. images/scenario2_avg_cost.png     — Avg cost bar chart (S2, all N averaged)
  4. images/scenario2_avg_priority.png — Avg wait-time per tier (S2, all N averaged)

Run: python generate_avg_graphs.py
"""

import os, random
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import networkx as nx
from collections import defaultdict

from priority_scheduler import Request, PriorityScheduler
from network_env import EdgeNetwork
from algorithms import ModelPlacement

# ── Config ────────────────────────────────────────────────────────────────────
ALPHA          = 0.8
FIXED_REQUESTS = 20
VAR_MIN, VAR_MAX = 10, 20
N_VALUES       = [20, 40, 60, 80]
K_VALUES       = [3, 6, 9, 12]
RANDOM_SEED    = 42
RUNS_PER_COMBO = 50
IMG_DIR        = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
os.makedirs(IMG_DIR, exist_ok=True)

TIERS = ["Diamond", "Platinum", "Gold", "Silver", "Free"]
PMAP = {
    "Diamond":  {"level": 1, "weight": 5},
    "Platinum": {"level": 2, "weight": 4},
    "Gold":     {"level": 3, "weight": 3},
    "Silver":   {"level": 4, "weight": 2},
    "Free":     {"level": 5, "weight": 1},
}
TIER_COLORS = {
    "Diamond": "#c0392b", "Platinum": "#e67e22",
    "Gold":    "#f39c12", "Silver":   "#27ae60", "Free": "#2980b9",
}
TIER_MARKERS = {
    "Diamond": "D", "Platinum": "^",
    "Gold":    "s", "Silver":   "o", "Free": "v",
}
DATA_KB = {"Diamond": 80, "Platinum": 60, "Gold": 40, "Silver": 20, "Free": 10}


def run_one(N, k, seed, scenario):
    """Run one (N, k) combo; scenario=1 → fixed, scenario=2 → variable."""
    random.seed(seed)
    np.random.seed(seed)

    rpt = FIXED_REQUESTS // len(TIERS)  # 4

    connectivity_prob = min(0.5, 12.0 / N)
    net = EdgeNetwork(num_nodes=N, connectivity_prob=connectivity_prob)
    teacher_node = random.randint(0, N - 1)
    G = net.graph
    placement = ModelPlacement(net)

    user_nodes = [n for n in range(N) if n != teacher_node]

    # Build per-node request counts & weights
    if scenario == 1:
        node_req = {u: {t: rpt for t in TIERS} for u in user_nodes}
        node_total = {u: FIXED_REQUESTS for u in user_nodes}
    else:
        node_total = {u: random.randint(VAR_MIN, VAR_MAX) for u in user_nodes}
        node_req = {}
        for u in user_nodes:
            base, rem = divmod(node_total[u], len(TIERS))
            node_req[u] = {t: base + (1 if i < rem else 0) for i, t in enumerate(TIERS)}

    node_weights = {
        u: sum(PMAP[t]["weight"] * node_req[u][t] for t in TIERS) for u in user_nodes
    }

    # ACF-SMP
    students_acf, acf_cost = placement.run_acf_smp(
        k, teacher_node, ALPHA, request_weights=node_weights
    )
    # Random
    _, rnd_cost = placement.run_random(
        k, teacher_node, rate=ALPHA, request_weights=node_weights
    )

    # Routing
    def nearest_student(nid):
        best, bd = teacher_node, float("inf")
        for s in students_acf:
            try:
                d = nx.shortest_path_length(G, nid, s, weight="weight")
                if d < bd: bd, best = d, s
            except: pass
        return best

    node_to_model = {n: nearest_student(n) for n in user_nodes}

    # PSA
    all_model_nodes = list(students_acf) + [teacher_node]
    schedulers = {n: PriorityScheduler(n) for n in all_model_nodes}

    arrival = 0.0
    for uid in user_nodes:
        target = node_to_model[uid]
        idx = 0
        for tier in TIERS:
            for r in range(node_req[uid][tier]):
                schedulers[target].enqueue(Request(
                    device_id=f"N{uid:02d}-{tier[:3]}-R{r}",
                    device_type="Q", subscription=tier,
                    priority_level=PMAP[tier]["level"],
                    weight=PMAP[tier]["weight"], node_id=uid,
                    data_size_kb=DATA_KB[tier],
                    arrival_time=arrival + idx * 0.05,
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

    tier_waits = {
        t: (agg[t]["wait"] / agg[t]["count"] if t in agg and agg[t]["count"] > 0 else 0.0)
        for t in TIERS
    }

    return acf_cost, rnd_cost, tier_waits


# ══════════════════════════════════════════════════════════════════════════════
#  COLLECT DATA — both scenarios
# ══════════════════════════════════════════════════════════════════════════════
for sc in [1, 2]:
    sc_label = "Fixed Load" if sc == 1 else "Variable Load"
    print(f"\n{'='*65}")
    print(f"  Scenario {sc}: {sc_label}  (runs={RUNS_PER_COMBO})")
    print(f"{'='*65}")

    # Storage: avg across all N for each k
    avg_acf_by_k = []
    avg_rnd_by_k = []
    avg_wait_by_k = {t: [] for t in TIERS}

    for k in K_VALUES:
        all_acf, all_rnd = [], []
        all_waits = {t: [] for t in TIERS}

        for N in N_VALUES:
            for run in range(RUNS_PER_COMBO):
                acf_c, rnd_c, tw = run_one(N, k, seed=RANDOM_SEED + run, scenario=sc)
                all_acf.append(acf_c)
                all_rnd.append(rnd_c)
                for t in TIERS:
                    all_waits[t].append(tw[t])

        avg_acf = np.mean(all_acf)
        avg_rnd = np.mean(all_rnd)
        improv  = ((avg_rnd - avg_acf) / avg_rnd) * 100

        avg_acf_by_k.append(avg_acf)
        avg_rnd_by_k.append(avg_rnd)
        for t in TIERS:
            avg_wait_by_k[t].append(np.mean(all_waits[t]))

        print(f"  k={k:>2}  ACF={avg_acf:>12.1f}  RND={avg_rnd:>12.1f}  Improv={improv:>+6.1f}%")

    # ── Graph 1: Average Cost Bar Chart ───────────────────────────────────
    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(K_VALUES))
    width = 0.35

    bars_acf = ax.bar(x - width/2, avg_acf_by_k, width,
                      label='PLBS-EN (Proposed)', color='#e74c3c',
                      edgecolor='black', linewidth=0.7)
    bars_rnd = ax.bar(x + width/2, avg_rnd_by_k, width,
                      label='R-SMP (Random)', color='#3498db',
                      edgecolor='black', linewidth=0.7)

    for bar in bars_acf:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + bar.get_height()*0.02,
                f'{bar.get_height():.0f}', ha='center', va='bottom',
                fontsize=8, fontweight='bold', color='#c0392b')
    for bar in bars_rnd:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + bar.get_height()*0.02,
                f'{bar.get_height():.0f}', ha='center', va='bottom',
                fontsize=8, fontweight='bold', color='#2980b9')

    for i, (av, rv) in enumerate(zip(avg_acf_by_k, avg_rnd_by_k)):
        imp = ((rv - av) / rv) * 100
        ax.annotate(f'-{imp:.1f}%', xy=(x[i], max(av, rv) * 1.06),
                    ha='center', fontsize=9, color='#27ae60', fontweight='bold')

    scenario_desc = (
        f"Scenario {sc}: Average Cost Across All Network Sizes (N=20,40,60,80)\n"
        f"({'Fixed 20 req/node' if sc == 1 else 'Variable 10-20 req/node'})"
    )
    ax.set_title(scenario_desc, fontsize=13, fontweight='bold')
    ax.set_xlabel("Number of Student Models (k)", fontsize=11)
    ax.set_ylabel("Average Expected Access Cost", fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels([f"k={k}" for k in K_VALUES])
    ax.legend(fontsize=10)
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()

    fname = os.path.join(IMG_DIR, f"scenario{sc}_avg_cost.png")
    plt.savefig(fname, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  -> Saved {fname}")

    # ── Graph 2: Average Priority Wait Time ───────────────────────────────
    fig, ax = plt.subplots(figsize=(9, 5))
    for t in TIERS:
        ax.plot(K_VALUES, avg_wait_by_k[t],
                color=TIER_COLORS[t], marker=TIER_MARKERS[t],
                linewidth=2.2, markersize=8,
                label=f"{t} (P{PMAP[t]['level']})")

    ax.set_title(
        f"Scenario {sc}: Average Wait Time by Tier Across All N\n"
        f"({'Fixed 20 req/node' if sc == 1 else 'Variable 10-20 req/node'})",
        fontsize=13, fontweight='bold'
    )
    ax.set_xlabel("Number of Student Models (k)", fontsize=11)
    ax.set_ylabel("Average Wait Time (seconds)", fontsize=11)
    ax.set_xticks(K_VALUES)
    ax.legend(title="Subscription Tier", fontsize=9, title_fontsize=9, loc='upper right')
    ax.grid(True, linestyle='--', alpha=0.5)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()

    fname = os.path.join(IMG_DIR, f"scenario{sc}_avg_priority.png")
    plt.savefig(fname, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  -> Saved {fname}")

print("\nDone! All 4 average graphs saved to images/ folder.")
