"""
ACF-SMP Placement Calculation Viewer
=====================================
Shows the step-by-step student model selection process for every
combination of N (20, 40, 60, 80) and k (3, 6, 9, 12).

For each round, prints:
  - Top-5 candidate nodes by priority-weighted gain
  - Which node was selected and why
  - Cost before and after placement
"""

import sys
import random
import numpy as np
import networkx as nx
from network_env import EdgeNetwork

# Force UTF-8 output on Windows
sys.stdout.reconfigure(encoding='utf-8')

ALPHA       = 0.8
N_VALUES    = [20, 40, 60, 80]
K_VALUES    = [3, 6, 9, 12]
RANDOM_SEED = 42

SUBSCRIPTION_ORDER = ["Diamond", "Platinum", "Gold", "Silver", "Free"]
PRIORITY_WEIGHTS   = {"Diamond": 5, "Platinum": 4, "Gold": 3, "Silver": 2, "Free": 1}


def priority_weighted_demand(num_nodes, fixed_requests=20):
    """Each node: 4 req x each tier weight summed = 60."""
    r_per_tier = fixed_requests // len(SUBSCRIPTION_ORDER)
    w_per_node = sum(PRIORITY_WEIGHTS[t] * r_per_tier for t in SUBSCRIPTION_ORDER)
    return {n: w_per_node for n in range(num_nodes)}


def acf_smp_verbose(net, k, teacher_node, alpha, request_weights):
    """
    Re-implements ACF-SMP with verbose per-round output.
    """
    G = net.graph
    nodes = list(G.nodes())
    candidates = [n for n in nodes if n != teacher_node]
    user_nodes  = candidates[:]

    # Pre-compute distances
    teacher_paths = dict(nx.single_source_dijkstra_path_length(G, teacher_node, weight='weight'))
    cand_dist = {}
    for c in candidates:
        cand_dist[c] = dict(nx.single_source_dijkstra_path_length(G, c, weight='weight'))

    def get_w(u):
        return request_weights.get(u, 1)

    teacher_cost = {u: (1 - alpha) * teacher_paths.get(u, 0) for u in user_nodes}
    current_best = {u: float('inf') for u in user_nodes}

    def total_cost():
        tc = 0.0
        for u in user_nodes:
            d_s = current_best[u] if current_best[u] != float('inf') else teacher_paths.get(u, 0)
            tc += get_w(u) * (alpha * d_s + teacher_cost[u])
        return tc

    selected  = []
    remaining = set(candidates)
    k_actual  = min(k, len(candidates))

    print(f"\n    Teacher node: {teacher_node}")
    print(f"    Evaluating {len(candidates)} candidate nodes for k={k_actual} placements")
    print(f"    Priority-weighted demand per node = {request_weights.get(0, 1)}")
    print(f"    Cost formula: C = sum_u [ W_u * (alpha * d(u,student) + (1-alpha) * d(u,teacher)) ]")

    for rnd in range(k_actual):
        cost_before = total_cost()
        gains = {}

        for c in remaining:
            gain = 0.0
            for u in user_nodes:
                new_d = cand_dist[c].get(u, float('inf'))
                old_d = current_best[u] if current_best[u] != float('inf') else teacher_paths.get(u, 0)
                if new_d < current_best[u]:
                    gain += get_w(u) * alpha * (old_d - new_d)
            gains[c] = gain

        best_node = max(gains, key=gains.get)
        best_gain = gains[best_node]

        # Update best distances
        for u in user_nodes:
            d_new = cand_dist[best_node].get(u, float('inf'))
            if d_new < current_best[u]:
                current_best[u] = d_new

        selected.append(best_node)
        remaining.remove(best_node)
        cost_after = total_cost()

        # Print top-5 candidates by gain for this round
        sorted_gains = sorted(gains.items(), key=lambda x: x[1], reverse=True)[:5]
        print(f"\n    [Round {rnd+1}]")
        print(f"    Cost before this round: {cost_before:.2f}")
        print(f"    Top-5 candidates by priority-weighted gain (Wx * alpha * dist_reduction):")
        print(f"    {'Node':<8} {'Gain (cost reduction)':>22}    {'Selected?'}")
        print(f"    {'-'*55}")
        for node, g in sorted_gains:
            marker = "<-- SELECTED" if node == best_node else ""
            print(f"    Node {node:<4}  gain = {g:>12.4f}               {marker}")
        print(f"    => Node {best_node} placed. Cost reduced by {best_gain:.4f}")
        print(f"    Cost after placing Node {best_node}: {cost_after:.2f}")

    final_cost = total_cost()
    print(f"\n    >>> Final student nodes selected: {selected}")
    print(f"    >>> Final total expected cost   : {final_cost:.2f}")
    return selected, final_cost


# ── Main ──────────────────────────────────────────────────────────────────────
SEP = "=" * 70

for N in N_VALUES:
    random.seed(RANDOM_SEED)
    np.random.seed(RANDOM_SEED)

    net          = EdgeNetwork(num_nodes=N, connectivity_prob=min(0.3, 6/N))
    teacher_node = random.randint(0, N - 1)
    node_weights = priority_weighted_demand(N)

    print(f"\n{SEP}")
    print(f"  N = {N} NODES  |  Alpha = {ALPHA}  |  Priority-Weighted Demand/node = {node_weights[0]}")
    print(SEP)

    summaries = []

    for k in K_VALUES:
        print(f"\n{'-'*70}")
        print(f"  N={N}, k={k}  |  Placing {k} student models among {N-1} candidates")
        print(f"{'-'*70}")

        selected, cost = acf_smp_verbose(net, k, teacher_node, ALPHA, node_weights)
        summaries.append((k, selected, cost))

    print(f"\n{'='*70}")
    print(f"  SUMMARY TABLE  N={N}")
    print(f"  {'k':<6} {'Student Nodes':<45} {'Total Cost'}")
    print(f"  {'-'*65}")
    for k, sel, cost in summaries:
        nodes_str = str(sel)[:42] + "..." if len(str(sel)) > 42 else str(sel)
        print(f"  {k:<6} {nodes_str:<45} {cost:.2f}")
    print()
