# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
"""
DEMO WALKTHROUGH - Fixed Request Scenario
==========================================
Small 6-node network, k=2 student models, 5 requests per node (1 per tier).
Shows every calculation step of:
  1. Network topology
  2. DAC (Demand Access Cost) calculation
  3. Greedy ACF-SMP student selection
  4. Priority-based request processing
  5. Summary stats
"""

import networkx as nx
import heapq
from collections import defaultdict

# ─────────────────────────────────────────────────
#  COLOUR helpers (terminal)
# ─────────────────────────────────────────────────
BOLD   = "\033[1m"
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
MAGENTA= "\033[95m"
RESET  = "\033[0m"

def header(txt):
    print(f"\n{BOLD}{CYAN}{'='*60}{RESET}")
    print(f"{BOLD}{CYAN}  {txt}{RESET}")
    print(f"{BOLD}{CYAN}{'='*60}{RESET}")

def section(txt):
    print(f"\n{BOLD}{YELLOW}  -- {txt} --{RESET}")

# ─────────────────────────────────────────────────
#  STEP 1 — Build a tiny, deterministic 6-node network
# ─────────────────────────────────────────────────
header("STEP 1  |  Network Topology")

#  Nodes: 0(Teacher), 1, 2, 3, 4, 5
#  Edges with fixed weights (bandwidth cost ~ lower is better)
#
#      0(T)
#     / \
#    1   2
#   / \ / \
#  3   4   5
#
TEACHER = 0
K       = 2          # place 2 student models
RATE    = 0.8        # alpha

G = nx.Graph()
G.add_nodes_from(range(6))
edges = [
    (0, 1, 3),   # T—1
    (0, 2, 7),   # T—2
    (1, 3, 2),   # 1—3
    (1, 4, 5),   # 1—4
    (2, 4, 4),   # 2—4
    (2, 5, 6),   # 2—5
    (3, 4, 8),   # 3—4 (cross link)
]
for u, v, w in edges:
    G.add_edge(u, v, weight=w)

print(f"\n  Nodes  : {list(G.nodes())}")
print(f"  Teacher: Node {TEACHER}  (red  — holds original model)")
print(f"  Clients: Nodes 1-5       (need inference services)")
print(f"  k      : {K}  student models to place")
print(f"  α(rate): {RATE}  (fraction of requests served by student)")
print()
print(f"  {'Edge':<12} {'Weight (cost)':>14}")
print(f"  {'─'*28}")
for u, v, w in edges:
    print(f"  Node {u} ── Node {v}  {w:>10}")

# ─────────────────────────────────────────────────
#  STEP 2 — Priority weights & fixed requests
# ─────────────────────────────────────────────────
header("STEP 2  |  Priority Tiers & Fixed Requests")

PRIORITY_MAP = {
    "Diamond":  {"priority_level": 1, "label": "CRITICAL",   "weight": 5},
    "Platinum": {"priority_level": 2, "label": "ULTRA_HIGH", "weight": 4},
    "Gold":     {"priority_level": 3, "label": "HIGH",       "weight": 3},
    "Silver":   {"priority_level": 4, "label": "MEDIUM",     "weight": 2},
    "Free":     {"priority_level": 5, "label": "LOW",        "weight": 1},
}
TIERS = ["Diamond", "Platinum", "Gold", "Silver", "Free"]

# Fixed: 1 request per tier per node  → 5 total per node
DATA_KB = {"Diamond": 80, "Platinum": 60, "Gold": 40, "Silver": 20, "Free": 10}

print(f"\n  Fixed request scheme: 1 request × 5 tiers = 5 requests/node")
print(f"  Total requests: {5 * 5} (5 client nodes × 5 requests)\n")
print(f"  {'Tier':<12} {'Priority Level':<18} {'Sched Weight':<16} {'Data (KB)':>10}")
print(f"  {'─'*60}")
for tier in TIERS:
    p = PRIORITY_MAP[tier]
    print(f"  {tier:<12} P{p['priority_level']} — {p['label']:<14} "
          f"w={p['weight']:<12} {DATA_KB[tier]:>10}")

# ─────────────────────────────────────────────────
#  STEP 3 — Compute priority-weighted demand per node
# ─────────────────────────────────────────────────
header("STEP 3  |  Priority-Weighted Node Demand (request_weights)")

#  node_weight = Σ (priority_weight × requests_per_tier)
#              = 5×1 + 4×1 + 3×1 + 2×1 + 1×1 = 15  (same for all nodes, balanced)
node_weight_value = sum(PRIORITY_MAP[t]["weight"] * 1 for t in TIERS)

print(f"\n  Formula : node_weight = Σ (priority_weight × requests_per_tier)")
print(f"  = (5×1) + (4×1) + (3×1) + (2×1) + (1×1)")
print(f"  = 5 + 4 + 3 + 2 + 1 = {node_weight_value}")
print(f"\n  Because all nodes send equal balanced traffic, every node")
print(f"  gets the same demand weight = {node_weight_value}\n")

user_nodes   = [n for n in G.nodes() if n != TEACHER]
request_wts  = {n: node_weight_value for n in user_nodes}
print(f"  {'Node':<8} {'Demand Weight'}")
print(f"  {'─'*24}")
for n, w in request_wts.items():
    print(f"  Node {n}    {w}")

# ─────────────────────────────────────────────────
#  STEP 4 — Precompute shortest paths
# ─────────────────────────────────────────────────
header("STEP 4  |  Shortest Path Distances (Dijkstra)")

# All-pair shortest paths for all nodes
all_path_lengths = dict(nx.all_pairs_dijkstra_path_length(G, weight='weight'))

teacher_paths = all_path_lengths[TEACHER]
section("Distance from Teacher (Node 0) to every node")
print(f"\n  {'Node':<8} {'Dist(Teacher→Node)':>20}")
print(f"  {'─'*30}")
for n in sorted(G.nodes()):
    print(f"  Node {n}    {teacher_paths[n]:>18}")

candidates = [n for n in G.nodes() if n != TEACHER]
section("Distance matrix: Candidate → User nodes")
print(f"\n  {'Cand\\User':<10}", end="")
for u in user_nodes:
    print(f"  Node{u:>2}", end="")
print()
print(f"  {'─'*50}")
cand_dist = {}
for c in candidates:
    cand_dist[c] = all_path_lengths[c]
    print(f"  Node {c:<6}", end="")
    for u in user_nodes:
        print(f"  {cand_dist[c][u]:>6}", end="")
    print()

# ─────────────────────────────────────────────────
#  STEP 5 — ACF-SMP Greedy Selection
# ─────────────────────────────────────────────────
header("STEP 5  |  ACF-SMP Greedy Student Model Selection")

def get_w(u): return request_wts.get(u, 1)

teacher_cost_per_user = {u: (1 - RATE) * teacher_paths.get(u, 0) for u in user_nodes}
current_best_dist     = {u: float('inf') for u in user_nodes}
selected   = []
remaining  = set(candidates)

print(f"\n  α={RATE}, so student contributes {RATE*100:.0f}% of expected cost")
print(f"  Formula: cost(u) = w(u) × [ α × dist(u,student) + (1-α) × dist(u,teacher) ]")

for round_num in range(1, K + 1):
    section(f"Round {round_num} — Evaluate all remaining candidate nodes")

    gains = {}
    print(f"\n  {'Cand':<8} {'Gain from adding candidate':>30}")
    print(f"  {'─'*55}")
    for c in sorted(remaining):
        gain = 0.0
        detail = []
        for u in user_nodes:
            new_d = cand_dist[c].get(u, float('inf'))
            old_d = current_best_dist[u]
            if old_d == float('inf'):
                old_d = teacher_paths.get(u, 0)  # fallback to teacher dist
            if new_d < current_best_dist[u]:
                marginal = get_w(u) * RATE * (old_d - new_d)
                gain += marginal
                detail.append(f"N{u}:+{marginal:.1f}")
        gains[c] = gain
        details_str = "  ".join(detail) if detail else "(no improvement)"
        print(f"  Node {c:<4}  gain={gain:>8.2f}   [{details_str}]")

    best = max(gains, key=gains.get)
    print(f"\n  {GREEN}► Best candidate = Node {best}  (gain = {gains[best]:.2f}){RESET}")
    print(f"  → Node {best} placed as Student Model #{round_num}")

    # Update best distances
    for u in user_nodes:
        d_new = cand_dist[best].get(u, float('inf'))
        if d_new < current_best_dist[u]:
            current_best_dist[u] = d_new

    selected.append(best)
    remaining.remove(best)

# ─────────────────────────────────────────────────
#  STEP 6 — Final Total Cost Calculation
# ─────────────────────────────────────────────────
header("STEP 6  |  Final Cost Calculation")

print(f"\n  Selected Student Nodes: {selected}")
print(f"\n  {'User':<8} {'w':<5} {'NearestSt':<12} {'d_s':<8} {'d_t':<8} {'Cost':<12}")
print(f"  {'─'*56}")
total_cost = 0.0
for u in user_nodes:
    best_s, best_d = None, float('inf')
    for s in selected:
        d = all_path_lengths[u][s]
        if d < best_d:
            best_d, best_s = d, s
    d_t   = teacher_paths[u]
    w     = get_w(u)
    cost  = w * (RATE * best_d + (1 - RATE) * d_t)
    total_cost += cost
    print(f"  Node {u:<4} {w:<5} Node {best_s:<8} {best_d:<8} {d_t:<8} {cost:<12.2f}")

print(f"\n  {BOLD}Total Expected Access Cost = {total_cost:.2f}{RESET}")

# ─────────────────────────────────────────────────
#  STEP 7 — Assign each client node to nearest student
# ─────────────────────────────────────────────────
header("STEP 7  |  Client → Nearest Student Assignment")

def nearest_student(nid):
    best_s, bd = None, float('inf')
    for s in selected:
        d = all_path_lengths[nid][s]
        if d < bd:
            bd, best_s = d, s
    return best_s, bd

all_model_nodes = selected + [TEACHER]
node_to_model = {}
print(f"\n  {'Client Node':<14} {'Nearest Student':<18} {'Dist'}")
print(f"  {'─'*42}")
for n in user_nodes:
    ns, nd = nearest_student(n)
    node_to_model[n] = ns
    print(f"  Node {n:<10} Node {ns:<14} {nd}")

# ─────────────────────────────────────────────────
#  STEP 8 — Priority Scheduler: Enqueue requests
# ─────────────────────────────────────────────────
header("STEP 8  |  Enqueueing Requests into Priority Queues")

class Request:
    def __init__(self, device_id, subscription, priority_level, node_id, data_size_kb, arrival_time):
        self.device_id      = device_id
        self.subscription   = subscription
        self.priority_level = priority_level
        self.node_id        = node_id
        self.data_size_kb   = data_size_kb
        self.arrival_time   = arrival_time
        self.start_time     = None
        self.finish_time    = None

    def __lt__(self, other):
        return self.priority_level < other.priority_level   # min-heap: lower = higher urgency

    def wait_time(self):
        return self.start_time - self.arrival_time if self.start_time is not None else None

schedulers = {n: [] for n in all_model_nodes}   # {model_node: min-heap}
all_requests = []

arrival = 0.0
req_counter = defaultdict(lambda: defaultdict(int))   # [model][tier]

print(f"\n  Generating 1 request per tier per client node ...")
print(f"  (Arrival spacing: 0.05 s between requests, 0.01 s between nodes)\n")

for node_id in user_nodes:
    target = node_to_model[node_id]
    for i, tier in enumerate(TIERS):
        req = Request(
            device_id      = f"N{node_id:02d}-{tier[:3]}-R0",
            subscription   = tier,
            priority_level = PRIORITY_MAP[tier]["priority_level"],
            node_id        = node_id,
            data_size_kb   = DATA_KB[tier],
            arrival_time   = arrival + i * 0.05,
        )
        heapq.heappush(schedulers[target], req)
        all_requests.append(req)
        req_counter[target][tier] += 1
    arrival += 0.01

# Summary of enqueued requests
section("Requests queued at each Model Node")
total_by_tier = defaultdict(int)
for model_node in all_model_nodes:
    q_snapshot = list(schedulers[model_node])
    if not q_snapshot:
        continue
    print(f"\n  {'─'*50}")
    print(f"  {MAGENTA}Model Node {model_node} — {len(q_snapshot)} requests queued{RESET}")
    print(f"  {'Tier':<12} {'Count':>8}")
    for tier in TIERS:
        cnt = req_counter[model_node][tier]
        total_by_tier[tier] += cnt
        bar = "█" * cnt
        print(f"    {tier:<12} {cnt:>4}  {bar}")

section("Total requests across ALL model nodes by tier")
print(f"\n  {'Tier':<12} {'Priority':<10} {'Total Requests':>16}  {'Bar'}")
print(f"  {'─'*52}")
grand_total = 0
for tier in TIERS:
    cnt  = total_by_tier[tier]
    grand_total += cnt
    bar  = "█" * cnt
    plvl = f"P{PRIORITY_MAP[tier]['priority_level']}"
    print(f"  {tier:<12} {plvl:<10} {cnt:>16}  {bar}")
print(f"  {'─'*52}")
print(f"  {'TOTAL':<12} {'':10} {grand_total:>16}")

# ─────────────────────────────────────────────────
#  STEP 9 — Process all queues
# ─────────────────────────────────────────────────
header("STEP 9  |  Processing Requests (Priority Order)")

PROCESSING_RATE = 500   # KB/sec

processed_all = []
for model_node in all_model_nodes:
    heap = schedulers[model_node]
    if not heap:
        continue
    print(f"\n  {MAGENTA}=== Model Node {model_node} (serving {len(heap)} requests) ==={RESET}")
    print(f"  {'#':<4} {'Request ID':<22} {'Tier':<12} {'Priority':<10} "
          f"{'DataKB':>7} {'ArriveT':>8} {'StartT':>8} {'WaitT':>8}")
    print(f"  {'─'*85}")
    current_time = 0.0
    idx = 0
    while heap:
        req          = heapq.heappop(heap)
        req.start_time  = max(current_time, req.arrival_time)
        proc_time    = req.data_size_kb / PROCESSING_RATE
        req.finish_time = req.start_time + proc_time
        current_time = req.finish_time
        processed_all.append(req)
        idx += 1
        wait = req.wait_time()
        print(f"  {idx:<4} {req.device_id:<22} {req.subscription:<12} "
              f"P{req.priority_level:<9} {req.data_size_kb:>7} "
              f"{req.arrival_time:>8.3f} {req.start_time:>8.3f} {wait:>8.4f}s")

# ─────────────────────────────────────────────────
#  STEP 10 — Final Statistics
# ─────────────────────────────────────────────────
header("STEP 10  |  Final Statistics — Wait Time by Subscription Tier")

tier_stats = defaultdict(lambda: {"count": 0, "total_wait": 0.0})
for req in processed_all:
    tier_stats[req.subscription]["count"] += 1
    tier_stats[req.subscription]["total_wait"] += req.wait_time()

print(f"\n  {'Tier':<12} {'Priority':<16} {'Requests':>10} {'Avg Wait (s)':>14}  {'Savings vs Free'}")
print(f"  {'─'*72}")
free_wait = None
rows = []
for tier in TIERS:
    s   = tier_stats[tier]
    n   = s["count"]
    avg = s["total_wait"] / n if n > 0 else 0
    rows.append((tier, n, avg))
    if tier == "Free":
        free_wait = avg

for tier, n, avg in rows:
    savings = ""
    if free_wait and tier != "Free":
        diff = free_wait - avg
        savings = f"{GREEN}↓ {diff:.4f}s faster{RESET}" if diff > 0 else "(same)"
    plvl = f"P{PRIORITY_MAP[tier]['priority_level']} {PRIORITY_MAP[tier]['label']}"
    print(f"  {tier:<12} {plvl:<16} {n:>10} {avg:>14.4f}  {savings}")

print(f"\n  {BOLD}Key Insight:{RESET}")
print(f"  Diamond (P1) has the LOWEST wait time — served first by min-heap.")
print(f"  Free    (P5) has the HIGHEST wait time — served last by min-heap.")
print(f"\n{'═'*62}")
print(f"  END OF DEMO WALKTHROUGH")
print(f"{'═'*62}\n")
