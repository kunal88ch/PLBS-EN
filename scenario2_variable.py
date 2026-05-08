"""
Scenario 2: Variable Requests per Node (Priority-Balanced)
===========================================================
Each node sends a VARIABLE total of REQ_MIN–REQ_MAX requests, distributed
as evenly as possible across all 5 subscription tiers.

Example: node with 12 requests → 3 Diamond, 3 Platinum, 2 Gold, 2 Silver, 2 Free
         node with 15 requests → 3 Diamond, 3 Platinum, 3 Gold, 3 Silver, 3 Free

ACF-SMP placement uses priority-weighted node demand so nodes with more
total requests (and hence more high-priority jobs) attract student models.

Graph saved as: scenario2_avg_wait.png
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
DATASET_PATH  = os.path.join(os.path.dirname(__file__), "archive", "insurance.csv")
NUM_NODES     = 40
K             = 6
ALPHA         = 0.8
REQ_MIN       = 10     # Min requests per node
REQ_MAX       = 15     # Max requests per node
RANDOM_SEED   = 42
# ──────────────────────────────────────────────────────────────────────────────

random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

SUBSCRIPTION_ORDER = ["Diamond", "Platinum", "Gold", "Silver", "Free"]
PRIORITY_MAP = {
    "Diamond":  {"priority_level": 1, "priority_name": "CRITICAL",    "weight": 5},
    "Platinum": {"priority_level": 2, "priority_name": "ULTRA_HIGH",  "weight": 4},
    "Gold":     {"priority_level": 3, "priority_name": "HIGH",        "weight": 3},
    "Silver":   {"priority_level": 4, "priority_name": "MEDIUM",      "weight": 2},
    "Free":     {"priority_level": 5, "priority_name": "LOW",         "weight": 1},
}
COLORS = {
    "Diamond": "#e74c3c", "Platinum": "#e67e22",
    "Gold":    "#f1c40f", "Silver":   "#2ecc71", "Free": "#3498db",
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
    Extra requests (remainder) go to the highest-priority tiers first.
    Returns a list of n_tiers counts that sum to `total`.

    Example: total=12, n_tiers=5 → [3, 3, 2, 2, 2]  (sums to 12)
             total=15, n_tiers=5 → [3, 3, 3, 3, 3]  (sums to 15)
    """
    base      = total // n_tiers
    remainder = total % n_tiers
    return [base + 1 if i < remainder else base for i in range(n_tiers)]

# ── Load dataset ───────────────────────────────────────────────────────────────
print("=" * 60)
print(f"  SCENARIO 2: Variable Requests per Node ({REQ_MIN}–{REQ_MAX} req/node)")
print("  Priority-Balanced: requests split evenly across tiers")
print("=" * 60)

df = pd.read_csv(DATASET_PATH)
df["subscription"]   = df.apply(assign_subscription, axis=1)
df["priority_level"] = df["subscription"].map(lambda s: PRIORITY_MAP[s]["priority_level"])
df["weight"]         = df["subscription"].map(lambda s: PRIORITY_MAP[s]["weight"])
df["query_kb"]       = (df["charges"] / 500).clip(1, 500).round().astype(int)

# ── Build per-tier user pools ─────────────────────────────────────────────────
tier_pool = {}
print("\n  Tier pool sizes (real dataset users):")
for tier in SUBSCRIPTION_ORDER:
    tier_pool[tier] = df[df["subscription"] == tier].to_dict("records")
    print(f"    [{tier}]: {len(tier_pool[tier])} users")

# ── Variable request counts per node ──────────────────────────────────────────
random.seed(RANDOM_SEED)
node_req_count = {n: random.randint(REQ_MIN, REQ_MAX) for n in range(NUM_NODES)}

# Distribute each node's total evenly across 5 tiers
# node_tier_counts[n] = {"Diamond": k1, "Platinum": k2, ...}  where Σki = node_req_count[n]
node_tier_counts = {}
for n, total in node_req_count.items():
    counts = distribute_evenly(total, len(SUBSCRIPTION_ORDER))
    node_tier_counts[n] = dict(zip(SUBSCRIPTION_ORDER, counts))

total_requests = sum(node_req_count.values())
print(f"\n  Total requests across all nodes: {total_requests}")
print(f"  Sample distributions (first 5 nodes):")
for n in range(5):
    tc = node_tier_counts[n]
    dist_str = " | ".join([f"{t}:{tc[t]}" for t in SUBSCRIPTION_ORDER])
    print(f"    Node {n:02d} (total={node_req_count[n]}): {dist_str}")

# ── Priority-weighted ACF-SMP placement ───────────────────────────────────────
# node_weight[n] = Σ (priority_weight_tier × count_for_that_tier at node n)
# Nodes with MORE total requests → higher weight → attract student models
# Remainder requests go to Diamond/Platinum first → slight extra pull for high-priority
node_weights = {}
for n in range(NUM_NODES):
    node_weights[n] = sum(
        PRIORITY_MAP[t]["weight"] * node_tier_counts[n][t]
        for t in SUBSCRIPTION_ORDER
    )

print(f"\n  Priority-weighted node demands:")
for n in range(0, NUM_NODES, 8):
    row_nodes = list(range(n, min(n + 8, NUM_NODES)))
    row_str   = "   " + "  ".join([f"N{i:02d}:{node_weights[i]:.0f}" for i in row_nodes])
    print(row_str)

net          = EdgeNetwork(num_nodes=NUM_NODES, connectivity_prob=min(0.3, 6/NUM_NODES))
random.seed(RANDOM_SEED)
teacher_node = random.randint(0, NUM_NODES - 1)

placement = ModelPlacement(net)
student_nodes, cost = placement.run_acf_smp(
    K, teacher_node, ALPHA, request_weights=node_weights
)
print(f"\n  Teacher node        : {teacher_node}")
print(f"  Student model nodes : {student_nodes}")
print(f"  Expected access cost: {cost:.2f}")

# ── Map every network node → nearest student model ────────────────────────────
G = net.graph

def nearest_student(nid):
    best, bd = teacher_node, float("inf")
    for s in student_nodes:
        try:
            d = nx.shortest_path_length(G, nid, s, weight="weight")
            if d < bd: bd, best = d, s
        except: pass
    return best

node_to_model = {n: nearest_student(n) for n in range(NUM_NODES)}

# ── Build priority queues ─────────────────────────────────────────────────────
all_model_nodes = list(student_nodes) + [teacher_node]
schedulers      = {n: PriorityScheduler(n) for n in all_model_nodes}

arrival = 0.0
for node_id in range(NUM_NODES):
    target  = node_to_model[node_id]
    req_idx = 0
    for tier in SUBSCRIPTION_ORDER:
        pool  = tier_pool[tier]
        count = node_tier_counts[node_id][tier]
        for r in range(count):
            user = pool[r % len(pool)]      # cycle through real users of that tier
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

# ── Aggregate results ─────────────────────────────────────────────────────────
agg = defaultdict(lambda: {"count": 0, "wait": 0.0})
for sched in schedulers.values():
    for tier, s in sched.get_stats().items():
        agg[tier]["count"] += s["count"]
        agg[tier]["wait"]  += s["avg_wait_sec"] * s["count"]

print(f"\n  {'Plan':<12} {'Priority':<14} {'Requests':<12} {'Avg Wait (sec)'}")
print(f"  {'-'*52}")
waits, labels, colors_list = [], [], []
for sub in SUBSCRIPTION_ORDER:
    if sub in agg and agg[sub]["count"] > 0:
        n = agg[sub]["count"]
        w = agg[sub]["wait"] / n
        print(f"  {sub:<12} {PRIORITY_MAP[sub]['priority_name']:<14} {n:<12} {w:.4f}")
        waits.append(w)
        labels.append(f"{sub}\n({PRIORITY_MAP[sub]['priority_name']})")
        colors_list.append(COLORS[sub])

# ── Bar Chart ─────────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.bar(labels, waits, color=colors_list, edgecolor='black', linewidth=0.8, width=0.5)

for bar, val in zip(bars, waits):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
            f'{val:.2f}s', ha='center', va='bottom', fontsize=11, fontweight='bold')

ax.set_title(
    f"Scenario 2: Variable {REQ_MIN}–{REQ_MAX} Req/Node  |  Priority-Balanced Tiers\n"
    "Average Wait Time by Subscription Tier",
    fontsize=13, fontweight='bold', pad=15
)
ax.set_xlabel("Subscription Tier", fontsize=12)
ax.set_ylabel("Average Wait Time (seconds)", fontsize=12)
ax.set_ylim(0, max(waits) * 1.25)
ax.grid(axis='y', linestyle='--', alpha=0.5)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

from matplotlib.patches import Patch
legend_elements = [
    Patch(facecolor=COLORS[s], edgecolor='black',
          label=f"{s} (P{PRIORITY_MAP[s]['priority_level']})")
    for s in SUBSCRIPTION_ORDER if s in agg
]
ax.legend(handles=legend_elements, loc='upper left', fontsize=9)

plt.tight_layout()
out = os.path.join(os.path.dirname(__file__), "scenario2_avg_wait.png")
plt.savefig(out, dpi=150, bbox_inches='tight')
plt.close()
print(f"\n  Graph saved -> scenario2_avg_wait.png")
print("=" * 60)
