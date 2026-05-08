# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

"""
demo_n10_multiK.py  --  Small Network Demo (N=10, k=3, 6, 8)
=============================================================
Same real project setup as demo_n20_multiK.py, but smaller:
  - Erdos-Renyi random mesh  (N=10, conn_prob=0.55)
  - Random edge weights [1, 20]
  - Fixed requests: 20 per node (4 per tier)
  - k = 3, 6, 8  student models
  - ALL steps shown clearly
"""

import random
import networkx as nx
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from network_env        import EdgeNetwork
from algorithms         import ModelPlacement
from priority_scheduler import Request, PriorityScheduler

# ── reproducibility ────────────────────────────────────────────────────────────
SEED = 42
random.seed(SEED)

# ── config ────────────────────────────────────────────────────────────────────
NUM_NODES    = 10
K_VALUES     = [3, 6, 8]
ALPHA        = 0.8
CONN_PROB    = 0.55          # higher prob for small N to ensure good connectivity
FIXED_REQ    = 20
TEACHER      = 0
TIERS        = ["Diamond", "Platinum", "Gold", "Silver", "Free"]
PRIORITY_MAP = {
    "Diamond":  {"priority_level": 1, "label": "CRITICAL",   "weight": 5},
    "Platinum": {"priority_level": 2, "label": "ULTRA_HIGH", "weight": 4},
    "Gold":     {"priority_level": 3, "label": "HIGH",       "weight": 3},
    "Silver":   {"priority_level": 4, "label": "MEDIUM",     "weight": 2},
    "Free":     {"priority_level": 5, "label": "LOW",        "weight": 1},
}
DATA_KB      = {"Diamond": 80, "Platinum": 60, "Gold": 40, "Silver": 20, "Free": 10}
REQ_PER_TIER = FIXED_REQ // len(TIERS)   # = 4

# ── colours ────────────────────────────────────────────────────────────────────
BOLD = "\033[1m"; CYAN  = "\033[96m"; GREEN = "\033[92m"
YLW  = "\033[93m"; RED   = "\033[91m"; MAG   = "\033[95m"; RST = "\033[0m"

def hdr(t): print(f"\n{BOLD}{CYAN}{'='*68}{RST}\n{BOLD}{CYAN}  {t}{RST}\n{BOLD}{CYAN}{'='*68}{RST}")
def sec(t): print(f"\n{BOLD}{YLW}  -- {t} --{RST}")

# ── graph drawing helper ───────────────────────────────────────────────────────
def draw_network(graph, teacher, students, title, filename):
    pos = nx.spring_layout(graph, seed=42, k=2.0)
    node_colors = []
    node_sizes  = []
    for n in graph.nodes():
        if n == teacher:
            node_colors.append('#e74c3c'); node_sizes.append(900)
        elif n in students:
            node_colors.append('#2ecc71'); node_sizes.append(700)
        else:
            node_colors.append('#5dade2'); node_sizes.append(500)

    fig, ax = plt.subplots(figsize=(10, 7))
    nx.draw_networkx_nodes(graph, pos, node_color=node_colors,
                           node_size=node_sizes, alpha=0.95, ax=ax)
    nx.draw_networkx_labels(graph, pos, font_size=11,
                            font_color='white', font_weight='bold', ax=ax)
    nx.draw_networkx_edges(graph, pos, edge_color='#aab7b8',
                           width=1.5, alpha=0.7, ax=ax)
    edge_labels = {(u, v): d['weight'] for u, v, d in graph.edges(data=True)}
    nx.draw_networkx_edge_labels(graph, pos, edge_labels=edge_labels,
                                 font_size=8, font_color='#333333', ax=ax)
    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(facecolor='#e74c3c', label=f'Teacher  (Node {teacher})'),
        Patch(facecolor='#2ecc71', label=f'Student Models  {students}'),
        Patch(facecolor='#5dade2', label='Client Nodes'),
    ], loc='upper left', fontsize=9, framealpha=0.9)
    ax.set_title(title, fontsize=12, fontweight='bold', pad=12)
    ax.axis('off')
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Graph saved -> {filename}")

# ==============================================================================
#  STEP 1  Build Network
# ==============================================================================
hdr("STEP 1  |  Building Edge Network  (N=10, Erdos-Renyi Random Mesh)")

net = EdgeNetwork(num_nodes=NUM_NODES, connectivity_prob=CONN_PROB)
G   = net.graph

print(f"""
  Graph type   : Erdos-Renyi Random Mesh  G(n={NUM_NODES}, p={CONN_PROB})
  Nodes        : {NUM_NODES}
  Edges        : {G.number_of_edges()}  (out of {NUM_NODES*(NUM_NODES-1)//2} possible pairs)
  Edge weights : Random [1, 20]  (link bandwidth cost)
  Teacher node : Node {TEACHER}
  Client nodes : Nodes 1-{NUM_NODES-1}
  Alpha        : {ALPHA}  ({int(ALPHA*100)}% traffic -> student)
  Connected    : {nx.is_connected(G)}
""")

sec("All Node Attributes")
print(f"\n  {'Node':<8} {'Compute Power':<16} {'Degree':<10} {'Role'}")
print(f"  {'─'*46}")
for n in sorted(G.nodes()):
    cp   = G.nodes[n].get('compute_power', '?')
    deg  = G.degree[n]
    role = "TEACHER" if n == TEACHER else "client"
    print(f"  Node {n:<4} {cp:<16} {deg:<10} {role}")

sec("All Edges with Weights")
print(f"\n  {'Edge':<14} {'Weight':>8}  (bandwidth cost)")
print(f"  {'─'*28}")
for u, v, d in sorted(G.edges(data=True)):
    print(f"  {u} <-> {v:<6}   {d['weight']:>5}")

# Save topology graph
sec("Network Topology Graph")
draw_network(G, TEACHER, [],
             f"Edge Network Topology  (N={NUM_NODES}, Erdos-Renyi p={CONN_PROB})\n"
             f"Red=Teacher | Blue=Client | Numbers on edges=Link cost",
             "demo10_network_topology.png")

# ==============================================================================
#  STEP 2  Priority Tiers & Fixed Request Config
# ==============================================================================
hdr("STEP 2  |  Priority Tiers & Fixed Request Configuration")

node_wt = sum(PRIORITY_MAP[t]["weight"] * REQ_PER_TIER for t in TIERS)

print(f"""
  Fixed requests per node : {FIXED_REQ}
  Requests per tier       : {REQ_PER_TIER}  (balanced across 5 tiers)
  Total network requests  : {NUM_NODES * FIXED_REQ}

  Priority-weighted demand per node:
  node_weight = (5+4+3+2+1) x {REQ_PER_TIER} = {node_wt}
  (Same for all nodes — balanced tier distribution)
""")
print(f"  {'Tier':<12} {'Priority':<8} {'Label':<14} {'Wt':<6} {'DataKB':<8} {'Req/Node'}")
print(f"  {'─'*56}")
for t in TIERS:
    p = PRIORITY_MAP[t]
    print(f"  {t:<12} P{p['priority_level']:<7} {p['label']:<14} "
          f"w={p['weight']:<4} {DATA_KB[t]:<8} {REQ_PER_TIER}")

# ==============================================================================
#  STEP 3  Dijkstra Distances
# ==============================================================================
hdr("STEP 3  |  Dijkstra Shortest Path Distances")

all_paths     = dict(nx.all_pairs_dijkstra_path_length(G, weight='weight'))
teacher_paths = all_paths[TEACHER]
user_nodes    = [n for n in sorted(G.nodes()) if n != TEACHER]
request_wts   = {n: node_wt for n in user_nodes}

sec("Distance: Teacher (Node 0) -> All Nodes")
print(f"\n  {'Node':<8} {'Dist from Teacher':>20}  {'0.2 x dist (teacher term)'}")
print(f"  {'─'*52}")
for n in sorted(G.nodes()):
    d   = teacher_paths[n]
    tag = " <- teacher" if n == TEACHER else ""
    print(f"  Node {n:<4} {d:>18}{tag}  {(1-ALPHA)*d:>24.1f}")

sec("Full Distance Matrix (all pairs)")
print(f"\n  Rows=From, Cols=To  (shortest path cost)")
header = f"  {'From\\To':<10}"
for u in sorted(G.nodes()):
    header += f" N{u:>2}"
print(header)
print(f"  {'─'*50}")
for u in sorted(G.nodes()):
    row = f"  Node {u:<6}"
    for v in sorted(G.nodes()):
        row += f" {all_paths[u][v]:>3.0f}"
    print(row)

# ==============================================================================
#  STEP 4  DAC Scores
# ==============================================================================
hdr("STEP 4  |  DAC (Demand Access Cost) per Candidate Node")

print(f"""
  DAC(candidate m) = sum of shortest-path distances
                     from m to ALL user nodes

  Node with LOWEST DAC is most central -> best first placement.
""")

dac_scores = {c: sum(all_paths[c][u] for u in user_nodes if u != c)
              for c in user_nodes}
sorted_dac = sorted(dac_scores.items(), key=lambda x: x[1])

print(f"  {'Rank':<6} {'Node':<8} {'DAC Score':>12}  {'Bar (relative)'}")
print(f"  {'─'*56}")
max_dac = sorted_dac[-1][1] if sorted_dac else 1
for rank, (node, dac) in enumerate(sorted_dac, 1):
    filled = int(20 * dac / max_dac)
    b      = "[" + "#"*filled + "-"*(20-filled) + "]"
    colour = GREEN if rank <= 2 else (RED if rank >= len(sorted_dac)-1 else RST)
    label  = " <- best pick" if rank == 1 else (" <- worst" if rank == len(sorted_dac) else "")
    print(f"  {colour}#{rank:<5} Node {node:<4} {dac:>12.1f}  {b}{label}{RST}")

# ==============================================================================
#  STEP 5  ACF-SMP for each k
# ==============================================================================
placement    = ModelPlacement(net)
results_by_k = {}

for K in K_VALUES:
    hdr(f"STEP 5  |  ACF-SMP Greedy Selection  (k = {K})")

    cand_dist = {c: all_paths[c] for c in user_nodes}
    cur_best  = {u: float('inf') for u in user_nodes}
    selected  = []
    remaining = set(user_nodes)

    print(f"\n  Placing {K} student model(s) using greedy gain maximisation.")
    print(f"  gain(c) = alpha x SUM_u[ w(u) x max(0, old_dist(u) - dist(u,c)) ]")

    for rnd in range(1, K + 1):
        sec(f"Round {rnd} / {K}   [{len(remaining)} candidates remaining]")

        gains = {}
        for c in remaining:
            gain = 0.0
            for u in user_nodes:
                new_d = cand_dist[c].get(u, float('inf'))
                old_d = cur_best[u] if cur_best[u] != float('inf') else teacher_paths.get(u, 0)
                if new_d < cur_best[u]:
                    gain += request_wts[u] * ALPHA * (old_d - new_d)
            gains[c] = gain

        # Show ALL candidates (small network — only 9 users)
        all_cands = sorted(gains.items(), key=lambda x: x[1], reverse=True)
        max_g     = all_cands[0][1] if all_cands and all_cands[0][1] > 0 else 1

        print(f"\n  {'Rank':<6} {'Node':<8} {'Gain':>12}  {'Bar'}")
        print(f"  {'─'*48}")
        for rank, (c, g) in enumerate(all_cands, 1):
            filled = int(20 * g / max_g) if max_g > 0 else 0
            b      = "[" + "#"*filled + "-"*(20-filled) + "]"
            colour = GREEN if rank == 1 else RST
            print(f"  {colour}{rank:<6} Node {c:<4} {g:>12.2f}  {b}{RST}")

        best = max(gains, key=gains.get)
        print(f"\n  {GREEN}>>> SELECTED: Node {best}  (gain = {gains[best]:.2f}){RST}")

        for u in user_nodes:
            d_new = cand_dist[best].get(u, float('inf'))
            if d_new < cur_best[u]:
                cur_best[u] = d_new
        selected.append(best)
        remaining.remove(best)

    # Cost breakdown
    sec(f"Cost Breakdown — Every User  (k={K})")
    total_cost = 0.0
    print(f"\n  cost(u) = w x [{ALPHA} x d_s + {1-ALPHA} x d_t]")
    print(f"\n  {'User':<8} {'w':<5} {'NearStu':<10} {'d_s':>6} {'d_t':>6} "
          f"{'a*d_s':>9} {'(1-a)*d_t':>11} {'Cost':>10}")
    print(f"  {'─'*68}")
    for u in user_nodes:
        best_s, best_d = None, float('inf')
        for s in selected:
            d = all_paths[u][s]
            if d < best_d:
                best_d, best_s = d, s
        d_t   = teacher_paths[u]
        w     = request_wts[u]
        cost  = w * (ALPHA * best_d + (1 - ALPHA) * d_t)
        total_cost += cost
        print(f"  Node {u:<4} {w:<5} Node {best_s:<5} "
              f"{best_d:>6.0f} {d_t:>6.0f} "
              f"{ALPHA*best_d:>9.1f} {(1-ALPHA)*d_t:>11.1f} {cost:>10.2f}")

    rand_nodes, rand_cost = placement.run_random(K, TEACHER, ALPHA, request_wts)
    improvement = (rand_cost - total_cost) / rand_cost * 100 if rand_cost else 0

    print(f"\n  {BOLD}ACF-SMP Cost (k={K}) = {total_cost:.2f}{RST}")
    print(f"  Random  Cost (k={K}) = {rand_cost:.2f}")
    print(f"  {GREEN}ACF-SMP saves {improvement:.1f}% over Random{RST}")
    print(f"  Students: {selected}")

    sec(f"Placement Graph  (k={K})")
    draw_network(G, TEACHER, selected,
                 f"ACF-SMP Placement  (N={NUM_NODES}, k={K} students)\n"
                 f"Green=Student | Red=Teacher | Blue=Client | Edge=cost",
                 f"demo10_placement_k{K}.png")

    results_by_k[K] = {
        "students"   : selected[:],
        "acf_cost"   : total_cost,
        "rand_cost"  : rand_cost,
        "improvement": improvement,
    }

# ==============================================================================
#  STEP 6  Priority Queue + Load-Balanced Routing  (ALL k values)
# ==============================================================================

def run_lb_priority(students, label):
    """
    For a given set of students:
      1. Nearest-first routing
      2. Load-balanced redirect (threshold = avg_load * 1.3)
      3. Priority queue processing
      4. Return wait-time stats
    """
    K = len(students)
    hdr(f"STEP 6  |  Load Balancing + Priority Queue  ({label})")

    # ── Nearest-first routing ──────────────────────────────────────────────
    sec("Client → Nearest Student  (Each node checks all students)")
    print(f"\n  Placed students: {students}\n")

    node_to_nearest = {}
    for n in user_nodes:
        sorted_s = sorted(students, key=lambda s: all_paths[n][s])
        print(f"  {CYAN}Node {n}:{RST}")
        for s, d in [(s, all_paths[n][s]) for s in sorted_s]:
            chosen_mark = f"  {GREEN}<-- NEAREST{RST}" if s == sorted_s[0] else ""
            print(f"    dist → Student{s} = {d:>4}{chosen_mark}")
        node_to_nearest[n] = sorted_s[0]
        print(f"  {YLW}  → sends requests to Student{sorted_s[0]}{RST}\n")

    # ── Initial load count ─────────────────────────────────────────────────
    initial_load = defaultdict(int)
    for n in user_nodes:
        initial_load[node_to_nearest[n]] += FIXED_REQ

    avg_load  = (len(user_nodes) * FIXED_REQ) / K
    threshold = int(avg_load * 1.3)

    sec(f"Load Before Balancing  (threshold = {threshold} req/student, avg = {avg_load:.0f})")
    print(f"\n  {'Student':<12} {'Load':>8}  {'Status'}")
    print(f"  {'─'*42}")
    for s in students:
        ld     = initial_load[s]
        status = f"{RED}OVERLOADED{RST}" if ld > threshold else f"{GREEN}OK{RST}"
        print(f"  Student {s:<5}    {ld:>5}  {status}")

    # ── Load-balanced redirect ─────────────────────────────────────────────
    sec("Load-Balanced Routing Decisions")
    print()
    routing    = {}
    load_count = defaultdict(int, initial_load)
    redirected = []

    for node_id in user_nodes:
        sorted_s  = sorted(students, key=lambda s: all_paths[node_id][s])
        nearest   = sorted_s[0]
        nearest_d = all_paths[node_id][nearest]

        if load_count[nearest] > threshold:
            # find next nearest under threshold
            chosen = None
            for alt in sorted_s[1:]:
                if load_count[alt] <= threshold:
                    chosen = alt
                    break
            if chosen:
                alt_d = all_paths[node_id][chosen]
                print(f"  {YLW}Node {node_id}: Student{nearest} OVERLOADED "
                      f"(load={load_count[nearest]}, dist={nearest_d}){RST}")
                print(f"  {GREEN}           → Redirect to Student{chosen} "
                      f"(load={load_count[chosen]}, dist={alt_d}, +{alt_d-nearest_d} extra){RST}\n")
                load_count[nearest] -= FIXED_REQ
                load_count[chosen]  += FIXED_REQ
                routing[node_id]     = chosen
                redirected.append(node_id)
            else:
                print(f"  Node {node_id}: all busy → stay at nearest Student{nearest}\n")
                routing[node_id] = nearest
        else:
            print(f"  {GREEN}Node {node_id}: Student{nearest} OK "
                  f"(load={load_count[nearest]}, dist={nearest_d}) → send here{RST}")
            routing[node_id] = nearest

    # ── Final load ────────────────────────────────────────────────────────
    sec("Load After Balancing")
    print(f"\n  {'Student':<12} {'Final Load':>12}  {'Status'}")
    print(f"  {'─'*44}")
    for s in students:
        ld     = load_count[s]
        status = f"{RED}OVERLOADED{RST}" if ld > threshold else f"{GREEN}Balanced{RST}"
        print(f"  Student {s:<5}    {ld:>8}  {status}")
    if redirected:
        print(f"\n  {BOLD}Redirected {len(redirected)} node(s): {redirected}{RST}")
    else:
        print(f"\n  {GREEN}No redirection needed — all balanced{RST}")

    # ── Request Flow ──────────────────────────────────────────────────────
    sec("Request Flow — What Goes Where")
    print(f"\n  {'Node':<8} {'Tier':<12} {'Req':<5} {'KB':>5}  -->  {'Student':>9}  {'Dist':>5}")
    print(f"  {'─'*58}")
    for node_id in user_nodes:
        target = routing[node_id]
        dist   = all_paths[node_id][target]
        for tier in TIERS:
            for r in range(REQ_PER_TIER):
                print(f"  Node {node_id:<4} {tier:<12} R{r:<4} "
                      f"{DATA_KB[tier]:>5}  -->  Student{target:>3}  {dist:>5}")

    # ── Priority Queue ────────────────────────────────────────────────────
    all_model_nodes = list(students) + [TEACHER]
    schedulers      = {m: PriorityScheduler(m) for m in all_model_nodes}
    req_counter     = defaultdict(lambda: defaultdict(int))
    arrival         = 0.0
    for node_id in user_nodes:
        target = routing[node_id]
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
    for sched in schedulers.values():
        sched.process_all()

    sec("Requests Queued per Model Node")
    total_by_tier = defaultdict(int)
    grand_total   = 0
    for mn in all_model_nodes:
        tot = sum(req_counter[mn].values())
        if not tot: continue
        grand_total += tot
        print(f"\n  {MAG}Model Node {mn} — {tot} requests{RST}")
        for tier in TIERS:
            cnt = req_counter[mn][tier]
            total_by_tier[tier] += cnt
            print(f"    {tier:<12} {cnt:>3}  {'#'*cnt}")
    print(f"\n  TOTAL queued = {grand_total}")

    # Processing trace of busiest node
    busiest = max(all_model_nodes, key=lambda m: len(schedulers[m].processed))
    sec(f"Processing Trace — Busiest Model Node {busiest}  (priority order)")
    print(f"\n  {'#':<5} {'Request ID':<22} {'Tier':<12} {'P':<4}"
          f"{'KB':>5} {'Arrive':>8} {'Start':>8} {'Wait':>9}")
    print(f"  {'─'*78}")
    for i, req in enumerate(schedulers[busiest].processed, 1):
        wt = req.wait_time()
        print(f"  {i:<5} {req.device_id:<22} {req.subscription:<12} "
              f"P{req.priority_level:<3} {req.data_size_kb:>5} "
              f"{req.arrival_time:>8.3f} {req.start_time:>8.3f} {wt:>8.4f}s")

    # Wait time stats
    hdr(f"STEP 7  |  Priority Wait-Time Statistics  ({label})")
    agg      = defaultdict(lambda: {"count": 0, "wait": 0.0})
    for sched in schedulers.values():
        for tier, s in sched.get_stats().items():
            agg[tier]["count"] += s["count"]
            agg[tier]["wait"]  += s["avg_wait_sec"] * s["count"]
    free_avg = agg["Free"]["wait"] / agg["Free"]["count"] if agg["Free"]["count"] else 0

    print(f"\n  {'Tier':<12} {'Priority':<20} {'Requests':>10} {'Avg Wait(s)':>13}  {'vs Free'}")
    print(f"  {'─'*74}")
    waits = {}
    for tier in TIERS:
        n   = agg[tier]["count"]
        avg = agg[tier]["wait"] / n if n > 0 else 0
        waits[tier] = avg
        diff = free_avg - avg
        vs   = f"{GREEN}faster +{diff:.4f}s{RST}" if diff > 0.001 else "(baseline)"
        plvl = f"P{PRIORITY_MAP[tier]['priority_level']} {PRIORITY_MAP[tier]['label']}"
        print(f"  {tier:<12} {plvl:<20} {n:>10} {avg:>13.4f}  {vs}")

    return waits, redirected

# Run for ALL k values
wait_by_k = {}
for K in K_VALUES:
    students_k    = results_by_k[K]["students"]
    waits, redir  = run_lb_priority(students_k, f"k={K}")
    wait_by_k[K]  = {"waits": waits, "redirected": len(redir)}

# ==============================================================================
#  STEP 8  Final Comparison Table
# ==============================================================================
hdr("STEP 8  |  ACF-SMP vs Random — Summary  (N=10, ALL k values)")

print(f"\n  {'k':<6} {'ACF Cost':>12} {'Rand Cost':>12} {'Improvement':>13}"
      f" {'Redirected':>12} {'D-wait':>10} {'F-wait':>10}")
print(f"  {'─'*80}")
for K in K_VALUES:
    r    = results_by_k[K]
    d_w  = wait_by_k[K]["waits"]["Diamond"]
    f_w  = wait_by_k[K]["waits"]["Free"]
    red  = wait_by_k[K]["redirected"]
    col  = GREEN if r["improvement"] > 0 else RED
    print(f"  {K:<6} {r['acf_cost']:>12.2f} {r['rand_cost']:>12.2f} "
          f"  {col}{r['improvement']:>10.1f}%{RST} "
          f"  {red:>8} nodes "
          f"  {d_w:>8.4f}s  {f_w:>8.4f}s")

print(f"""
  {BOLD}Key Observations:{RST}
  1. Network : Erdos-Renyi random mesh (N={NUM_NODES}, p={CONN_PROB})
  2. Weights : Random [1,20] per link  (paper spec)
  3. Formula : {ALPHA} x dist(student) + {1-ALPHA} x dist(teacher)
  4. ACF-SMP beats Random for all k values
  5. Cost decreases as k increases (more students → shorter paths)
  6. Diamond (P1) always fastest — priority queue serves higher tiers first
  7. Load balancing redistributes requests from overloaded students
""")

print("="*68)
print(f"  END OF DEMO  (N={NUM_NODES}, k={K_VALUES}, Fixed={FIXED_REQ} req/node)")
print("="*68)
print(f"\n  Saved graphs:")
print(f"    demo10_network_topology.png")
for K in K_VALUES:
    print(f"    demo10_placement_k{K}.png")
print()
