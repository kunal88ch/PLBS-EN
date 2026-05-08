"""
Real Dataset Priority-Based Request Processing
================================================
Dataset: archive/insurance.csv  (1338 real patient records)
Columns: age, sex, bmi, children, smoker, region, charges

Goal 1 (Done): ACF-SMP places student AI models at optimal edge nodes
Goal 2 (This): User requests processed by subscription priority at each model node

Subscription Assignment (based on actual patient data):
  Diamond  -> Smoker AND age>=50 AND bmi>=30   (Very high risk)
  Platinum -> Smoker OR  age>=55               (High risk)
  Gold     -> bmi>=30 AND age>=40              (Moderate-high risk)
  Silver   -> age>=30                          (Standard)
  Free     -> age<30, non-smoker, bmi<30       (Young & healthy)
"""

import os, random
import numpy as np
import pandas as pd
from collections import defaultdict

from priority_scheduler import Request, PriorityScheduler
from network_env import EdgeNetwork
from algorithms import ModelPlacement

# --- Config ----------------------------------------------------------------
DATASET_PATH = os.path.join(os.path.dirname(__file__), "archive", "insurance.csv")
NUM_NODES    = 40
K            = 6
ALPHA        = 0.8   # probability student model handles request
RANDOM_SEED  = 42
# ---------------------------------------------------------------------------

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


def assign_subscription(row):
    """Map real patient risk factors to subscription tier."""
    age    = row["age"]
    bmi    = row["bmi"]
    smoker = row["smoker"] == "yes"
    charge = row["charges"]

    if smoker and age >= 50 and bmi >= 30:   return "Diamond"
    if charge > 40000:                        return "Diamond"
    if smoker or age >= 55:                   return "Platinum"
    if charge > 20000:                        return "Platinum"
    if bmi >= 30 and age >= 40:              return "Gold"
    if charge > 10000:                        return "Gold"
    if age >= 30:                             return "Silver"
    return "Free"


# -- Step 1: Load Real Dataset ---------------------------------------------
print("=" * 65)
print("  Real Insurance Dataset  Priority-Based Edge AI Processing")
print(f"  Dataset: {DATASET_PATH}")
print("=" * 65)

df = pd.read_csv(DATASET_PATH)
print(f"\n[Data] Loaded {len(df)} real patient records")
print(f"       Columns: {list(df.columns)}")

# Add user_id and edge node assignment
df["user_id"] = [f"USR-{i+1:04d}" for i in range(len(df))]
np.random.seed(RANDOM_SEED)
df["node_id"] = np.random.randint(0, NUM_NODES, size=len(df))

# Assign subscription based on real risk factors
df["subscription"]    = df.apply(assign_subscription, axis=1)
df["priority_level"]  = df["subscription"].map(lambda s: PRIORITY_MAP[s]["priority_level"])
df["priority_name"]   = df["subscription"].map(lambda s: PRIORITY_MAP[s]["priority_name"])
df["weight"]          = df["subscription"].map(lambda s: PRIORITY_MAP[s]["weight"])

# Requests per session: premium users query more often
df["req_per_session"] = df["weight"] * np.random.randint(2, 6, size=len(df))

# Query size in KB: higher charges = more complex query
df["query_kb"] = (df["charges"] / 500).clip(1, 500).round().astype(int)

# Save enriched dataset
out_path = os.path.join(os.path.dirname(__file__), "insurance_with_priority.csv")
cols_to_save = ["user_id","age","sex","bmi","children","smoker","region","charges",
                "subscription","priority_level","priority_name","weight","node_id",
                "req_per_session","query_kb"]
df[cols_to_save].to_csv(out_path, index=False)
print(f"[Data] Enriched dataset saved -> 'insurance_with_priority.csv'")

# -- Dataset Distribution --------------------------------------------------
print(f"\n{'-'*65}")
print(f"  Subscription Distribution (from real patient data)")
print(f"{'-'*65}")
print(f"  {'Plan':<12} {'Priority':<14} {'Users':<8} {'Avg Age':<10} {'Smokers':<10} {'Avg Charges'}")
print(f"  {'-'*60}")
for sub in SUBSCRIPTION_ORDER:
    s = df[df["subscription"] == sub]
    if len(s):
        smokers = (s["smoker"] == "yes").sum()
        print(f"  {sub:<12} {PRIORITY_MAP[sub]['priority_name']:<14} {len(s):<8} "
              f"{s['age'].mean():<10.1f} {smokers:<10} ${s['charges'].mean():,.0f}")

# -- Step 2: ACF-SMP (Goal 1) ---------------------------------------------
print(f"\n{'-'*65}")
print(f"  Goal 1: ACF-SMP  Placing {K} Student Models on {NUM_NODES} Edge Nodes")
print(f"{'-'*65}")

net = EdgeNetwork(num_nodes=NUM_NODES, connectivity_prob=min(0.3, 6/NUM_NODES))
teacher_node = random.randint(0, NUM_NODES - 1)

# Weight demand by priority  request rate (Diamond users pull models toward them)
node_weights = defaultdict(float)
for _, row in df.iterrows():
    node_weights[int(row["node_id"])] += row["weight"] * row["req_per_session"]

placement = ModelPlacement(net)
student_nodes, cost = placement.run_acf_smp(
    K, teacher_node, ALPHA, request_weights=dict(node_weights)
)
print(f"  Teacher model node      : {teacher_node}")
print(f"  Student model nodes     : {student_nodes}")
print(f"  Total expected cost     : {cost:.2f}")

# -- Step 3: Route each user to nearest student model ---------------------
import networkx as nx
G = net.graph

def nearest_model(nid):
    best, bd = teacher_node, float("inf")
    for s in student_nodes:
        try:
            d = nx.shortest_path_length(G, nid, s, weight="weight")
            if d < bd: bd, best = d, s
        except: pass
    return best

df["assigned_model"] = df["node_id"].apply(nearest_model)

# -- Step 4: Priority Queue at each Student Model (Goal 2) ----------------
print(f"\n{'-'*65}")
print(f"  Goal 2: Priority Queue  Processing Requests by Subscription")
print(f"{'-'*65}")

all_nodes  = list(student_nodes) + [teacher_node]
schedulers = {n: PriorityScheduler(n) for n in all_nodes}

arrival = 0.0
for _, row in df.iterrows():
    target  = int(row["assigned_model"])
    num_req = int(row["req_per_session"])
    for r in range(num_req):
        schedulers[target].enqueue(Request(
            device_id      = row["user_id"],
            device_type    = f"Age{row['age']}_{'Smoker' if row['smoker']=='yes' else 'NonSmoker'}",
            subscription   = row["subscription"],
            priority_level = int(row["priority_level"]),
            weight         = int(row["weight"]),
            node_id        = int(row["node_id"]),
            data_size_kb   = int(row["query_kb"]),
            arrival_time   = arrival + r * 0.05,
        ))
    arrival += 0.01

for sched in schedulers.values():
    sched.process_all()

# -- Step 5: Results -------------------------------------------------------
agg = defaultdict(lambda: {"count": 0, "wait": 0.0})
for sched in schedulers.values():
    for tier, s in sched.get_stats().items():
        agg[tier]["count"] += s["count"]
        agg[tier]["wait"]  += s["avg_wait_sec"] * s["count"]

print(f"\n  {'Plan':<12} {'Priority':<14} {'Requests':<12} {'Avg Wait (sec)':<18} {'Result'}")
print(f"  {'-'*66}")

waits = {sub: agg[sub]["wait"] / agg[sub]["count"]
         for sub in SUBSCRIPTION_ORDER if sub in agg and agg[sub]["count"] > 0}
min_w, max_w = min(waits.values()), max(waits.values())

for sub in SUBSCRIPTION_ORDER:
    if sub in waits:
        n, w = agg[sub]["count"], waits[sub]
        tag = " FIRST (SLA met)" if w == min_w else ("!! LAST" if w == max_w else "")
        print(f"  {sub:<12} {PRIORITY_MAP[sub]['priority_name']:<14} "
              f"{n:<12} {w:<18.4f} {tag}")

speedup = max_w / min_w if min_w > 0 else 1
print(f"\n  Diamond users served {speedup:.1f}x faster than Free users.")
print(f"  Real high-risk patients (smokers, elderly) get priority AI access.")
print("=" * 65)
