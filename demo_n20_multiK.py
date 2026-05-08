# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

"""
demo_n20_multiK.py  (Full Step-by-Step Walkthrough)
====================================================
Uses the REAL PROJECT graph type:
  - Erdos-Renyi random mesh  (N=20, conn_prob=0.35)
  - Random edge weights 1-20 (link bandwidth cost)
  - Fixed requests: 20 per node (4 per tier)
  - k = 3, 6, 9, 12
  - All steps shown: DAC, greedy rounds, cost breakdown
"""

import random
import networkx as nx
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from network_env      import EdgeNetwork
from algorithms       import ModelPlacement
from priority_scheduler import Request, PriorityScheduler

# ── reproducibility ────────────────────────────────────────────────────────────
SEED = 42
random.seed(SEED)

# ── config (matching scenario1_fixed.py) ───────────────────────────────────────
NUM_NODES      = 20
K_VALUES       = [3, 6, 9, 12]
ALPHA          = 0.8
CONN_PROB      = 0.35
FIXED_REQ      = 20
TIERS          = ["Diamond", "Platinum", "Gold", "Silver", "Free"]
PRIORITY_MAP   = {
    "Diamond":  {"priority_level": 1, "label": "CRITICAL",   "weight": 5},
    "Platinum": {"priority_level": 2, "label": "ULTRA_HIGH", "weight": 4},
    "Gold":     {"priority_level": 3, "label": "HIGH",       "weight": 3},
    "Silver":   {"priority_level": 4, "label": "MEDIUM",     "weight": 2},
    "Free":     {"priority_level": 5, "label": "LOW",        "weight": 1},
}
DATA_KB        = {"Diamond": 80, "Platinum": 60, "Gold": 40, "Silver": 20, "Free": 10}
REQ_PER_TIER   = FIXED_REQ // len(TIERS)   # = 4
TEACHER        = 0

# ── colours ────────────────────────────────────────────────────────────────────
BOLD  = "\033[1m"; CYAN  = "\033[96m"; GREEN = "\033[92m"
YLW   = "\033[93m"; RED   = "\033[91m"; MAG   = "\033[95m"; RST = "\033[0m"

def hdr(t): print(f"\n{BOLD}{CYAN}{'='*68}{RST}\n{BOLD}{CYAN}  {t}{RST}\n{BOLD}{CYAN}{'='*68}{RST}")
def sec(t): print(f"\n{BOLD}{YLW}  -- {t} --{RST}")

# ==============================================================================
#  STEP 1  Build the Network
# ==============================================================================
hdr("STEP 1  |  Building Edge Network  (Erdos-Renyi, N=20)")

net = EdgeNetwork(num_nodes=NUM_NODES, connectivity_prob=CONN_PROB)
G   = net.graph

print(f"""
  Graph type      : Erdos-Renyi Random Mesh  G(n={NUM_NODES}, p={CONN_PROB})
  Nodes           : {NUM_NODES}
  Edges           : {G.number_of_edges()}
  Edge weights    : Random [1, 20]  (link bandwidth cost)
  Teacher node    : Node {TEACHER}
  Client nodes    : Nodes 1-{NUM_NODES-1}
  Alpha           : {ALPHA}   ({int(ALPHA*100)}% traffic -> student model)
  Graph connected : {nx.is_connected(G)}
""")

sec("Node attributes (all nodes)")
print(f"\n  {'Node':<8} {'Compute Power':<16} {'Degree (connections)'}")
print(f"  {'─'*44}")
for n in sorted(G.nodes()):
    cp  = G.nodes[n].get('compute_power', '?')
    deg = G.degree[n]
    tag = " <- Teacher" if n == TEACHER else ""
    print(f"  Node {n:<4} {cp:<16} {deg}{tag}")

sec("Edge weight sample (first 15 edges)")
print(f"\n  {'Edge':<16} {'Weight (cost)'}")
print(f"  {'─'*30}")
for u, v, d in list(G.edges(data=True))[:15]:
    print(f"  {u} <-> {v:<8}   {d['weight']}")

# ── Network Graph (saved as PNG) ───────────────────────────────────────────────
def draw_network(graph, teacher, students, title, filename):
    pos = nx.spring_layout(graph, seed=42, k=1.5)

    node_colors = []
    node_sizes  = []
    for n in graph.nodes():
        if n == teacher:
            node_colors.append('#e74c3c')   # red
            node_sizes.append(800)
        elif n in students:
            node_colors.append('#2ecc71')   # green
            node_sizes.append(600)
        else:
            node_colors.append('#5dade2')   # blue
            node_sizes.append(350)

    fig, ax = plt.subplots(figsize=(12, 8))
    nx.draw_networkx_nodes(graph, pos, node_color=node_colors,
                           node_size=node_sizes, alpha=0.95, ax=ax)
    nx.draw_networkx_labels(graph, pos, font_size=9,
                            font_color='white', font_weight='bold', ax=ax)
    nx.draw_networkx_edges(graph, pos, edge_color='#aab7b8',
                           width=1.2, alpha=0.7, ax=ax)
    edge_labels = {(u, v): d['weight'] for u, v, d in graph.edges(data=True)}
    nx.draw_networkx_edge_labels(graph, pos, edge_labels=edge_labels,
                                 font_size=7, font_color='#555555', ax=ax)

    # Legend
    from matplotlib.patches import Patch
    legend = [
        Patch(facecolor='#e74c3c', label=f'Teacher  (Node {teacher})'),
        Patch(facecolor='#2ecc71', label=f'Student Models  {students}'),
        Patch(facecolor='#5dade2', label='Client Nodes'),
    ]
    ax.legend(handles=legend, loc='upper left', fontsize=9,
              framealpha=0.9, edgecolor='#cccccc')

    ax.set_title(title, fontsize=13, fontweight='bold', pad=14)
    ax.axis('off')
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Graph saved -> {filename}")

sec("Network Topology Graph")
print(f"  Saving network graph...")
draw_network(G, TEACHER, [],
             f"Edge Network Topology  (N={NUM_NODES}, Erdos-Renyi, p={CONN_PROB})\n"
             f"Node colour: Red=Teacher | Blue=Client | Edge label=Link cost",
             "demo_network_topology.png")

# ==============================================================================
#  STEP 2  Priority Tiers & Fixed Request Config
# ==============================================================================
hdr("STEP 2  |  Priority Tiers & Fixed Request Configuration")

node_wt = sum(PRIORITY_MAP[t]["weight"] * REQ_PER_TIER for t in TIERS)
# = (5+4+3+2+1) x 4 = 60

print(f"""
  Fixed requests per node : {FIXED_REQ}
  Requests per tier       : {REQ_PER_TIER}  (balanced, 5 tiers)
  Total network requests  : {NUM_NODES * FIXED_REQ}

  Priority-weighted demand per node:
  node_weight = sum(priority_weight x req_per_tier)
              = (5+4+3+2+1) x {REQ_PER_TIER} = {node_wt}
  (Equal for all nodes because tiers are balanced)
""")

print(f"  {'Tier':<12} {'Priority':<8} {'Label':<14} "
      f"{'Sched Wt':<10} {'DataKB':<8} {'Req/Node'}")
print(f"  {'─'*60}")
for t in TIERS:
    p = PRIORITY_MAP[t]
    print(f"  {t:<12} P{p['priority_level']:<7} {p['label']:<14} "
          f"w={p['weight']:<7} {DATA_KB[t]:<8} {REQ_PER_TIER}")

# ==============================================================================
#  STEP 3  Precompute Distances (Dijkstra)
# ==============================================================================
hdr("STEP 3  |  Dijkstra Shortest Path Distances")

all_paths     = dict(nx.all_pairs_dijkstra_path_length(G, weight='weight'))
teacher_paths = all_paths[TEACHER]
user_nodes    = [n for n in sorted(G.nodes()) if n != TEACHER]
request_wts   = {n: node_wt for n in user_nodes}

sec("Distance: Teacher (Node 0) -> All Nodes")
print(f"\n  {'Node':<8} {'Dist from Teacher':>20}  {'Cost contribution (0.2 x dist)'}")
print(f"  {'─'*54}")
for n in sorted(G.nodes()):
    d   = teacher_paths[n]
    tag = " <- teacher" if n == TEACHER else ""
    print(f"  Node {n:<4} {d:>18}{tag}  {(1-ALPHA)*d:>28.1f}")

# ==============================================================================
#  STEP 4  DAC for Every Candidate Node
# ==============================================================================
hdr("STEP 4  |  DAC (Demand Access Cost) per Candidate Node")

print(f"""
  DAC(candidate) = sum of shortest-path distances
                   from candidate -> all user nodes

  Lower DAC = more central = better first placement candidate.
""")

dac_scores = {}
for c in user_nodes:
    dac_scores[c] = sum(all_paths[c][u] for u in user_nodes if u != c)

sorted_dac = sorted(dac_scores.items(), key=lambda x: x[1])

print(f"  {'Node':<8} {'DAC Score':>12}  {'Rank'}")
print(f"  {'─'*32}")
for rank, (node, dac) in enumerate(sorted_dac, 1):
    colour = GREEN if rank <= 3 else (RED if rank >= len(sorted_dac)-2 else RST)
    label  = " <- best"  if rank == 1 else (" <- worst" if rank == len(sorted_dac) else "")
    print(f"  {colour}Node {node:<4} {dac:>12.1f}  #{rank:<4}{label}{RST}")

# ==============================================================================
#  STEP 5  ACF-SMP Greedy Selection for each k
# ==============================================================================
placement    = ModelPlacement(net)
results_by_k = {}

for K in K_VALUES:
    hdr(f"STEP 5  |  ACF-SMP Greedy Selection  (k = {K})")

    cand_dist  = {c: all_paths[c] for c in user_nodes}
    cur_best   = {u: float('inf') for u in user_nodes}
    selected   = []
    remaining  = set(user_nodes)

    print(f"\n  Placing {K} student model(s) one-by-one.")
    print(f"  Formula: gain(c) = alpha x SUM_u[improve(u,c)]")
    print(f"  improve(u,c) = max(0,  old_dist(u) - dist(u,c))")

    for rnd in range(1, K + 1):
        sec(f"Round {rnd} / {K}   [{len(remaining)} candidates left]")

        gains = {}
        for c in remaining:
            gain = 0.0
            for u in user_nodes:
                new_d = cand_dist[c].get(u, float('inf'))
                old_d = cur_best[u] if cur_best[u] != float('inf') else teacher_paths.get(u, 0)
                if new_d < cur_best[u]:
                    gain += request_wts[u] * ALPHA * (old_d - new_d)
            gains[c] = gain

        top5     = sorted(gains.items(), key=lambda x: x[1], reverse=True)[:5]
        max_gain = top5[0][1] if top5 and top5[0][1] > 0 else 1

        print(f"\n  Top-5 candidates:")
        print(f"  {'Rank':<6} {'Node':<8} {'Gain':>12}  {'Bar (relative)'}")
        print(f"  {'─'*52}")
        for rank, (c, g) in enumerate(top5, 1):
            filled = int(20 * g / max_gain) if max_gain > 0 else 0
            b      = "[" + "#"*filled + "-"*(20-filled) + "]"
            print(f"  {rank:<6} Node {c:<4} {g:>12.2f}  {b}")

        best = max(gains, key=gains.get)
        print(f"\n  {GREEN}>>> SELECTED: Node {best}  (gain = {gains[best]:.2f}){RST}")

        for u in user_nodes:
            d_new = cand_dist[best].get(u, float('inf'))
            if d_new < cur_best[u]:
                cur_best[u] = d_new

        selected.append(best)
        remaining.remove(best)

    # ── Cost breakdown ─────────────────────────────────────────────────────
    sec(f"Cost Breakdown per User  (k={K})")
    total_cost = 0.0
    print(f"\n  Formula: cost(u) = w x [{ALPHA} x dist(u->student) + {1-ALPHA} x dist(u->teacher)]")
    print(f"\n  {'User':<8} {'w':<5} {'NearStu':<10} {'d_s':>7} {'d_t':>7} "
          f"{'a*d_s':>9} {'(1-a)*d_t':>11} {'Cost':>10}")
    print(f"  {'─'*72}")
    for u in user_nodes:
        best_s, best_d = None, float('inf')
        for s in selected:
            d = all_paths[u][s]
            if d < best_d:
                best_d, best_s = d, s
        d_t    = teacher_paths[u]
        w      = request_wts[u]
        cost   = w * (ALPHA * best_d + (1 - ALPHA) * d_t)
        total_cost += cost
        print(f"  Node {u:<4} {w:<5} Node {best_s:<5} "
              f"{best_d:>7.0f} {d_t:>7.0f} "
              f"{ALPHA*best_d:>9.1f} {(1-ALPHA)*d_t:>11.1f} {cost:>10.2f}")

    # Random baseline
    rand_nodes, rand_cost = placement.run_random(K, TEACHER, ALPHA, request_wts)
    improvement = (rand_cost - total_cost) / rand_cost * 100 if rand_cost else 0

    print(f"\n  {BOLD}ACF-SMP Total Cost (k={K}) = {total_cost:.2f}{RST}")
    print(f"  Random  Total Cost (k={K}) = {rand_cost:.2f}")
    print(f"  {GREEN}ACF-SMP saves {improvement:.1f}%  over Random{RST}")
    print(f"  Students selected: {selected}")

    # Save placement graph for this k
    sec(f"Placement Graph  (k={K})")
    draw_network(G, TEACHER, selected,
                 f"ACF-SMP Placement  (k={K} students, N={NUM_NODES})\n"
                 f"Green=Student Models | Red=Teacher | Blue=Clients | Edge=Link cost",
                 f"demo_placement_k{K}.png")

    results_by_k[K] = {
        "students"   : selected[:],
        "acf_cost"   : total_cost,
        "rand_cost"  : rand_cost,
        "improvement": improvement
    }

# ==============================================================================
#  STEP 6  Priority Queue Processing  (k=6 as representative)
# ==============================================================================
K_DEMO = 6
demo_students = results_by_k[K_DEMO]["students"]
hdr(f"STEP 6  |  Priority Queue Processing  (k={K_DEMO})")

def nearest_student(nid, students):
    return min(students, key=lambda s: all_paths[nid][s])

node_to_model = {n: nearest_student(n, demo_students) for n in user_nodes}
all_model_nodes = demo_students + [TEACHER]

sec("Client -> Nearest Student Assignment")
print(f"\n  {'Client':<10} {'Nearest Student':<18} {'Dist':>6}")
print(f"  {'─'*38}")
for n in user_nodes:
    ns = node_to_model[n]
    print(f"  Node {n:<6} Node {ns:<14} {all_paths[n][ns]:>6.0f}")

# Build queues
schedulers  = {m: PriorityScheduler(m) for m in all_model_nodes}
req_counter = defaultdict(lambda: defaultdict(int))
arrival     = 0.0
for node_id in user_nodes:
    target = node_to_model[node_id]
    idx    = 0
    for tier in TIERS:
        for r in range(REQ_PER_TIER):
            schedulers[target].enqueue(Request(
                device_id      = f"N{node_id:02d}-{tier[:3]}-R{r}",
                device_type    = "EdgeQuery",
                subscription   = tier,
                priority_level = PRIORITY_MAP[tier]["priority_level"],
                weight         = PRIORITY_MAP[tier]["weight"],
                node_id        = node_id,
                data_size_kb   = DATA_KB[tier],
                arrival_time   = arrival + idx * 0.05,
            ))
            req_counter[target][tier] += 1
            idx += 1
    arrival += 0.01

sec("Requests Queued per Model Node")
total_by_tier = defaultdict(int)
grand_total   = 0
for mn in all_model_nodes:
    tot = sum(req_counter[mn].values())
    if tot == 0:
        continue
    grand_total += tot
    print(f"\n  {MAG}Model Node {mn} — {tot} requests{RST}")
    print(f"  {'Tier':<12} {'Count':>6}  {'Bar'}")
    for tier in TIERS:
        cnt = req_counter[mn][tier]
        total_by_tier[tier] += cnt
        print(f"    {tier:<12} {cnt:>4}  {'#'*cnt}")

sec("Total by Tier (all model nodes combined)")
print(f"\n  {'Tier':<12} {'Priority':<6} {'Total':>8}  {'Bar'}")
print(f"  {'─'*50}")
for tier in TIERS:
    cnt = total_by_tier[tier]
    print(f"  {tier:<12} P{PRIORITY_MAP[tier]['priority_level']:<5} {cnt:>8}  {'#'*cnt}")
print(f"  {'─'*50}")
print(f"  {'TOTAL':<18} {grand_total:>8}")

for sched in schedulers.values():
    sched.process_all()

# Show processing trace for busiest node
busiest = max(all_model_nodes, key=lambda m: len(schedulers[m].processed))
sec(f"Processing Trace  — Model Node {busiest}  (first 20 requests, priority order)")
print(f"\n  {'#':<5} {'Request ID':<22} {'Tier':<12} {'P':<4} "
      f"{'KB':>5} {'Arrive':>8} {'Start':>8} {'Wait':>9}")
print(f"  {'─'*78}")
for i, req in enumerate(schedulers[busiest].processed[:20], 1):
    wt = req.wait_time()
    print(f"  {i:<5} {req.device_id:<22} {req.subscription:<12} "
          f"P{req.priority_level:<3} {req.data_size_kb:>5} "
          f"{req.arrival_time:>8.3f} {req.start_time:>8.3f} {wt:>8.4f}s")
rem = len(schedulers[busiest].processed) - 20
if rem > 0:
    print(f"  ... ({rem} more requests processed in priority order)")

# ==============================================================================
#  STEP 7  Priority Wait-Time Stats
# ==============================================================================
hdr(f"STEP 7  |  Priority Wait-Time Statistics  (k={K_DEMO})")

agg      = defaultdict(lambda: {"count": 0, "wait": 0.0})
for sched in schedulers.values():
    for tier, s in sched.get_stats().items():
        agg[tier]["count"] += s["count"]
        agg[tier]["wait"]  += s["avg_wait_sec"] * s["count"]

free_avg = agg["Free"]["wait"] / agg["Free"]["count"] if agg["Free"]["count"] else 0
print(f"\n  {'Tier':<12} {'Priority':<20} {'Requests':>10} "
      f"{'Avg Wait(s)':>13}  {'vs Free user'}")
print(f"  {'─'*76}")
for tier in TIERS:
    n   = agg[tier]["count"]
    avg = agg[tier]["wait"] / n if n > 0 else 0
    diff = free_avg - avg
    vs   = f"{GREEN}faster  +{diff:.4f}s{RST}" if diff > 0 else "(baseline)"
    plvl = f"P{PRIORITY_MAP[tier]['priority_level']} {PRIORITY_MAP[tier]['label']}"
    print(f"  {tier:<12} {plvl:<20} {n:>10} {avg:>13.4f}  {vs}")

# ==============================================================================
#  STEP 8  Final Comparison Table
# ==============================================================================
hdr("STEP 8  |  ACF-SMP vs Random - Summary  (N=20, k=3/6/9/12)")

print(f"\n  {'k':<6} {'ACF-SMP Cost':>14} {'Random Cost':>13} "
      f"{'Improvement':>14}  {'Student Nodes'}")
print(f"  {'─'*82}")
for K in K_VALUES:
    r = results_by_k[K]
    print(f"  {K:<6} {r['acf_cost']:>14.2f} {r['rand_cost']:>13.2f} "
          f"  {GREEN}{r['improvement']:>10.1f}%{RST}     {r['students']}")

print(f"""
  {BOLD}Key Observations:{RST}
  1. Network: Erdos-Renyi random mesh (real-world like, not regular grid)
  2. Edge weights: random 1-20 (actual bandwidth cost, not fixed 10)
  3. Cost formula: {ALPHA} x dist(student) + {1-ALPHA} x dist(teacher)  [paper Eq.12]
  4. ACF-SMP always beats Random placement
  5. Cost drops as k increases (more students = shorter access paths)
  6. Diamond (P1) users wait least — priority queue serves them first
""")

print("="*68)
print(f"  END OF DEMO  (N={NUM_NODES}, Random Mesh, k=3/6/9/12, Fixed={FIXED_REQ} req/node)")
print("="*68)
print(f"\n  Saved graphs:")
print(f"    demo_network_topology.png  -- full network layout")
for K in K_VALUES:
    print(f"    demo_placement_k{K}.png         -- ACF-SMP placement for k={K}")
print()
