"""
Scenario 1: Fixed Requests per Node (Priority-Balanced)
=========================================================
Every node sends exactly FIXED_REQUESTS = 20 requests, split EVENLY across
all 5 subscription tiers: 4 Diamond + 4 Platinum + 4 Gold + 4 Silver + 4 Free.

ACF-SMP placement uses priority-weighted node demand so the algorithm is
aware of the value (not just the count) of traffic at each node.

Graph saved as: scenario1_avg_wait.png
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
DATASET_PATH      = os.path.join(os.path.dirname(__file__), "archive", "insurance.csv")
NUM_NODES         = 40
K                 = 6
ALPHA             = 0.8
FIXED_REQUESTS    = 20      # Total requests per node  (must be divisible by 5)
RANDOM_SEED       = 42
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

# ── Load dataset ───────────────────────────────────────────────────────────────
print("=" * 60)
print("  SCENARIO 1: Fixed Requests per Node (20 req/node)")
print("  Priority-Balanced: 4 requests per tier per node")
print("=" * 60)

df = pd.read_csv(DATASET_PATH)
df["subscription"]   = df.apply(assign_subscription, axis=1)
df["priority_level"] = df["subscription"].map(lambda s: PRIORITY_MAP[s]["priority_level"])
df["weight"]         = df["subscription"].map(lambda s: PRIORITY_MAP[s]["weight"])
df["query_kb"]       = (df["charges"] / 500).clip(1, 500).round().astype(int)

# ── Build per-tier user pools ─────────────────────────────────────────────────
# Each pool holds real users of that tier — used to pick realistic data_size_kb
tier_pool = {}
print("\n  Tier pool sizes (real dataset users):")
for tier in SUBSCRIPTION_ORDER:
    tier_pool[tier] = df[df["subscription"] == tier].to_dict("records")
    print(f"    [{tier}]: {len(tier_pool[tier])} users")

# ── Requests per tier per node ────────────────────────────────────────────────
assert FIXED_REQUESTS % len(SUBSCRIPTION_ORDER) == 0, \
    "FIXED_REQUESTS must be divisible by 5 for equal tier distribution"
REQUESTS_PER_TIER = FIXED_REQUESTS // len(SUBSCRIPTION_ORDER)   # = 4

print(f"\n  Distribution: {REQUESTS_PER_TIER} requests × 5 tiers = {FIXED_REQUESTS} total per node")
print(f"  Total requests: {NUM_NODES * FIXED_REQUESTS}")

# ── Priority-weighted ACF-SMP placement ───────────────────────────────────────
# node_weight = Σ (priority_weight × requests_per_tier) for all 5 tiers
# Because distribution is balanced, all nodes have equal weight here —
# this is the correct baseline: placement is purely distance-driven.
node_weight_value = sum(
    PRIORITY_MAP[t]["weight"] * REQUESTS_PER_TIER for t in SUBSCRIPTION_ORDER
)   # = 5*4 + 4*4 + 3*4 + 2*4 + 1*4 = 4 * 15 = 60

node_weights = {n: node_weight_value for n in range(NUM_NODES)}
print(f"\n  Priority-weighted demand per node = {node_weight_value} (uniform — balanced tiers)")

net          = EdgeNetwork(num_nodes=NUM_NODES, connectivity_prob=min(0.3, 6/NUM_NODES))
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
        pool = tier_pool[tier]
        for r in range(REQUESTS_PER_TIER):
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
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
            f'{val:.2f}s', ha='center', va='bottom', fontsize=11, fontweight='bold')

ax.set_title(
    f"Scenario 1: Fixed 20 Req/Node  |  Priority-Balanced: {REQUESTS_PER_TIER} req/tier\n"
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
          label=f"{s} (P{PRIORITY_MAP[s]['priority_level']}) — {REQUESTS_PER_TIER} req/node")
    for s in SUBSCRIPTION_ORDER if s in agg
]
ax.legend(handles=legend_elements, loc='upper left', fontsize=9)

plt.tight_layout()
out = os.path.join(os.path.dirname(__file__), "scenario1_avg_wait.png")
plt.savefig(out, dpi=150, bbox_inches='tight')
plt.close()
print(f"\n  Graph saved -> scenario1_avg_wait.png")
print("=" * 60)
