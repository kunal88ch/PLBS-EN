# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

"""
demo_full_sweep.py
==================
Full sweep demo:
  N = 20, 30, 60, 80  nodes
  k =  3,  6,  9, 12  student models
  Fixed 20 requests/node, 5 priority tiers
  Real load-balanced routing + priority scheduling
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

SEED = 42
random.seed(SEED)

# ── parameters ────────────────────────────────────────────────────────────────
NODE_SIZES   = [20, 30, 60, 80]
K_VALUES     = [3, 6, 9, 12]
ALPHA        = 0.8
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
REQ_PER_TIER = FIXED_REQ // len(TIERS)   # 4
NODE_WT      = sum(PRIORITY_MAP[t]["weight"] * REQ_PER_TIER for t in TIERS)  # 60

CONN_PROB    = {20: 0.35, 30: 0.30, 60: 0.25, 80: 0.20}

# ── colors ────────────────────────────────────────────────────────────────────
BOLD = "\033[1m"; CYAN  = "\033[96m"; GREEN = "\033[92m"
YLW  = "\033[93m"; RED   = "\033[91m"; MAG   = "\033[95m"; RST = "\033[0m"

def hdr(t): print(f"\n{BOLD}{CYAN}{'='*72}{RST}\n{BOLD}{CYAN}  {t}{RST}\n{BOLD}{CYAN}{'='*72}{RST}")
def sec(t): print(f"\n{BOLD}{YLW}  >> {t}{RST}")
def bar20(val, mx): f = int(20*val/mx) if mx else 0; return "[" + "#"*f + "-"*(20-f) + "]"

# ── helpers ───────────────────────────────────────────────────────────────────
def build_network(N):
    """Build Erdos-Renyi mesh for given N."""
    random.seed(SEED)
    return EdgeNetwork(num_nodes=N, connectivity_prob=CONN_PROB[N])

def run_acf_smp(G, user_nodes, teacher_paths, all_paths, request_wts, K):
    """Greedy ACF-SMP placement — returns selected list."""
    cand_dist = {c: all_paths[c] for c in user_nodes}
    cur_best  = {u: float('inf') for u in user_nodes}
    selected  = []
    remaining = set(user_nodes)
    for _ in range(K):
        gains = {}
        for c in remaining:
            g = 0.0
            for u in user_nodes:
                nd = cand_dist[c].get(u, float('inf'))
                od = cur_best[u] if cur_best[u] != float('inf') else teacher_paths.get(u, 0)
                if nd < cur_best[u]:
                    g += request_wts[u] * ALPHA * (od - nd)
            gains[c] = g
        best = max(gains, key=gains.get)
        for u in user_nodes:
            dn = cand_dist[best].get(u, float('inf'))
            if dn < cur_best[u]: cur_best[u] = dn
        selected.append(best)
        remaining.remove(best)
    return selected

def calc_total_cost(user_nodes, selected, all_paths, teacher_paths, request_wts):
    """Compute total expected access cost."""
    total = 0.0
    for u in user_nodes:
        best_d = min(all_paths[u][s] for s in selected)
        d_t    = teacher_paths[u]
        total += request_wts[u] * (ALPHA * best_d + (1 - ALPHA) * d_t)
    return total

def load_balanced_routing(user_nodes, students, all_paths, FIXED_REQ, k):
    """
    Real load-balanced routing:
    - threshold = avg_load * 1.3  (30% above average)
    - if nearest student > threshold  → redirect to next nearest with load <= threshold
    Returns: routing dict {node → student}, final load dict
    """
    threshold = int((len(user_nodes) * FIXED_REQ / k) * 1.3)

    # Initial nearest-first load
    load = defaultdict(int)
    nearest = {}
    for n in user_nodes:
        ns = min(students, key=lambda s: all_paths[n][s])
        nearest[n] = ns
        load[ns] += FIXED_REQ

    # Redirect overloaded
    routing    = {}
    redirected = []
    for n in user_nodes:
        sorted_stu = sorted(students, key=lambda s: all_paths[n][s])
        chosen     = sorted_stu[0]
        if load[chosen] > threshold:
            for alt in sorted_stu[1:]:
                if load[alt] <= threshold:
                    load[chosen] -= FIXED_REQ
                    load[alt]    += FIXED_REQ
                    chosen        = alt
                    redirected.append(n)
                    break
        routing[n] = chosen
    return routing, dict(load), redirected, threshold

def run_priority_queue(user_nodes, routing, students, TEACHER_NODE):
    """Build and process priority queues at each student model."""
    all_model_nodes = list(students) + [TEACHER_NODE]
    schedulers      = {m: PriorityScheduler(m) for m in all_model_nodes}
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
                idx += 1
        arrival += 0.01
    for sched in schedulers.values():
        sched.process_all()
    return schedulers

def get_wait_stats(schedulers):
    """Aggregate wait times by tier across all schedulers."""
    agg = defaultdict(lambda: {"count": 0, "wait": 0.0})
    for sched in schedulers.values():
        for tier, s in sched.get_stats().items():
            agg[tier]["count"] += s["count"]
            agg[tier]["wait"]  += s["avg_wait_sec"] * s["count"]
    return {t: agg[t]["wait"]/agg[t]["count"] if agg[t]["count"] else 0 for t in TIERS}

def save_placement_graph(G, teacher, students, N, K, filename):
    """Save network graph PNG."""
    pos         = nx.spring_layout(G, seed=42, k=1.5)
    nc          = ['#e74c3c' if n == teacher else '#2ecc71' if n in students
                   else '#5dade2' for n in G.nodes()]
    ns          = [800 if n == teacher else 550 if n in students else 250 for n in G.nodes()]
    fig, ax     = plt.subplots(figsize=(12, 8))
    nx.draw_networkx_nodes(G, pos, node_color=nc, node_size=ns, alpha=0.92, ax=ax)
    if N <= 30:
        nx.draw_networkx_labels(G, pos, font_size=8, font_color='white',
                                font_weight='bold', ax=ax)
        el = {(u,v): d['weight'] for u,v,d in G.edges(data=True)}
        nx.draw_networkx_edge_labels(G, pos, edge_labels=el, font_size=6,
                                     font_color='#555', ax=ax)
    nx.draw_networkx_edges(G, pos, edge_color='#aab7b8', width=0.8, alpha=0.6, ax=ax)
    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(facecolor='#e74c3c', label=f'Teacher (Node {teacher})'),
        Patch(facecolor='#2ecc71', label=f'Students k={K}: {students}'),
        Patch(facecolor='#5dade2', label='Client Nodes'),
    ], loc='upper left', fontsize=8, framealpha=0.9)
    ax.set_title(f"ACF-SMP Placement  N={N}, k={K}  |  "
                 f"Red=Teacher | Green=Student | Blue=Client", fontsize=11, pad=10)
    ax.axis('off'); plt.tight_layout()
    plt.savefig(filename, dpi=130, bbox_inches='tight'); plt.close()
    print(f"    Saved -> {filename}")

# ==============================================================================
#  MAIN SWEEP
# ==============================================================================
all_results = {}   # {(N, K): {acf_cost, rand_cost, wait_times, redirected_count}}

for N in NODE_SIZES:
    hdr(f"NETWORK  N={N}  |  Erdos-Renyi Mesh  (p={CONN_PROB[N]})")

    net          = build_network(N)
    G            = net.graph
    all_paths    = dict(nx.all_pairs_dijkstra_path_length(G, weight='weight'))
    teacher_paths = all_paths[TEACHER]
    user_nodes   = [n for n in sorted(G.nodes()) if n != TEACHER]
    request_wts  = {n: NODE_WT for n in user_nodes}
    placement    = ModelPlacement(net)

    print(f"\n  Nodes={N}  |  Edges={G.number_of_edges()}  "
          f"|  Connected={nx.is_connected(G)}  |  "
          f"Total requests={N*FIXED_REQ}")

    for K in K_VALUES:
        sec(f"k = {K}  student models")

        # ── ACF-SMP Placement ──────────────────────────────────────────────
        selected    = run_acf_smp(G, user_nodes, teacher_paths, all_paths, request_wts, K)
        acf_cost    = calc_total_cost(user_nodes, selected, all_paths, teacher_paths, request_wts)
        _, rand_cost = placement.run_random(K, TEACHER, ALPHA, request_wts)
        improvement  = (rand_cost - acf_cost) / rand_cost * 100 if rand_cost else 0

        print(f"\n  ACF-SMP students : {selected}")
        print(f"  ACF-SMP Cost     : {acf_cost:.2f}")
        print(f"  Random Cost      : {rand_cost:.2f}")
        print(f"  {GREEN}Improvement      : {improvement:.1f}%{RST}")

        # ── Load-Balanced Routing ──────────────────────────────────────────
        routing, final_load, redirected, threshold = \
            load_balanced_routing(user_nodes, selected, all_paths, FIXED_REQ, K)

        print(f"\n  Load Balancing   : threshold={threshold} req/student")
        print(f"  {'Student':<12} {'Load':>8}  {'Bar'}")
        print(f"  {'─'*42}")
        max_load = max(final_load.get(s,0) for s in selected) or 1
        for s in selected:
            ld = final_load.get(s, 0)
            status = f" {RED}OVER{RST}" if ld > threshold else f" {GREEN}OK{RST}"
            print(f"  Student {s:<5}    {ld:>5}  {bar20(ld,max_load)}{status}")
        if redirected:
            print(f"  {YLW}Redirected {len(redirected)} node(s) to less-loaded students{RST}")
        else:
            print(f"  {GREEN}All nodes balanced — no redirection needed{RST}")

        # ── Priority Queue Processing ──────────────────────────────────────
        schedulers  = run_priority_queue(user_nodes, routing, selected, TEACHER)
        wait_stats  = get_wait_stats(schedulers)
        free_avg    = wait_stats["Free"]

        print(f"\n  Priority Wait Times:")
        print(f"  {'Tier':<12} {'P':<5} {'Avg Wait(s)':>13}  {'vs Free'}")
        print(f"  {'─'*52}")
        for tier in TIERS:
            avg  = wait_stats[tier]
            diff = free_avg - avg
            vs   = f"{GREEN}faster +{diff:.3f}s{RST}" if diff > 0.001 else "(baseline)"
            plvl = f"P{PRIORITY_MAP[tier]['priority_level']}"
            print(f"  {tier:<12} {plvl:<5} {avg:>13.4f}  {vs}")

        # ── Save Graph ────────────────────────────────────────────────────
        save_placement_graph(G, TEACHER, selected, N, K,
                             f"sweep_N{N}_k{K}.png")

        all_results[(N, K)] = {
            "selected"  : selected,
            "acf_cost"  : acf_cost,
            "rand_cost" : rand_cost,
            "improvement": improvement,
            "redirected" : len(redirected),
            "threshold"  : threshold,
            "wait"       : wait_stats,
        }

# ==============================================================================
#  FINAL RESULTS TABLE
# ==============================================================================
hdr("FINAL RESULTS — All N x k Combinations")

print(f"\n  {'N':<6} {'k':<5} {'ACF Cost':>12} {'Rand Cost':>11} "
      f"{'Improvement':>13} {'Redirected':>12} {'D-wait(s)':>11} {'F-wait(s)':>11}")
print(f"  {'─'*90}")

for N in NODE_SIZES:
    first = True
    for K in K_VALUES:
        r = all_results[(N, K)]
        d_wait = r["wait"]["Diamond"]
        f_wait = r["wait"]["Free"]
        n_str  = str(N) if first else ""
        first  = False
        imp_col = GREEN if r["improvement"] > 0 else RED
        print(f"  {n_str:<6} {K:<5} {r['acf_cost']:>12.2f} {r['rand_cost']:>11.2f} "
              f"  {imp_col}{r['improvement']:>10.1f}%{RST} "
              f"  {r['redirected']:>8} nodes "
              f"  {d_wait:>9.4f}s  {f_wait:>9.4f}s")
    print(f"  {'─'*90}")

# ── Summary by N ──────────────────────────────────────────────────────────────
sec("Average Improvement by Network Size")
print()
for N in NODE_SIZES:
    avg_imp  = sum(all_results[(N,K)]["improvement"] for K in K_VALUES) / len(K_VALUES)
    avg_d    = sum(all_results[(N,K)]["wait"]["Diamond"] for K in K_VALUES) / len(K_VALUES)
    avg_f    = sum(all_results[(N,K)]["wait"]["Free"]    for K in K_VALUES) / len(K_VALUES)
    total_red = sum(all_results[(N,K)]["redirected"] for K in K_VALUES)
    colour   = GREEN if avg_imp > 0 else RED
    print(f"  N={N:<4}  Avg improvement={colour}{avg_imp:>6.1f}%{RST}  "
          f"Diamond avg wait={avg_d:.4f}s  Free avg wait={avg_f:.4f}s  "
          f"Total redirects={total_red}")

# ── Summary by k ──────────────────────────────────────────────────────────────
sec("Average Improvement by k (number of students)")
print()
for K in K_VALUES:
    avg_imp  = sum(all_results[(N,K)]["improvement"] for N in NODE_SIZES) / len(NODE_SIZES)
    avg_cost = sum(all_results[(N,K)]["acf_cost"]    for N in NODE_SIZES) / len(NODE_SIZES)
    colour   = GREEN if avg_imp > 0 else RED
    print(f"  k={K:<4}  Avg improvement={colour}{avg_imp:>6.1f}%{RST}  "
          f"Avg ACF-SMP cost={avg_cost:.2f}")

# ── Saved Graphs ──────────────────────────────────────────────────────────────
sec("Saved Graph Files")
print()
for N in NODE_SIZES:
    for K in K_VALUES:
        print(f"    sweep_N{N}_k{K}.png")

print(f"\n{'='*72}")
print(f"  END  —  {len(NODE_SIZES)*len(K_VALUES)} combinations tested")
print(f"  N in {NODE_SIZES}  |  k in {K_VALUES}")
print(f"  Network: Erdos-Renyi Mesh  |  Weights [1,20]  |  Alpha={ALPHA}")
print(f"  Priority: Diamond=P1 (CRITICAL) ... Free=P5 (LOW)")
print(f"  Routing : Load-balanced (30% above avg threshold)")
print(f"{'='*72}\n")
