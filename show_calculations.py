from network_env import EdgeNetwork
import networkx as nx

# ==========================================
# PAPER EXAMPLE SETTINGS (Figure 3)
# ==========================================
# Nodes: 8 (A, B, C, D, E, F, G, H)
# Teacher: Node 'D'
# Users: Node 'B' and Node 'E'
# Student Models to Place: 2 (Example)
# ==========================================

def show_detailed_calculations():
    print("--- PAPER EXAMPLE WALKTHROUGH (Fig. 3) ---")
    
    # 1. Create a Network (Manually constructed to mimic an 8-node mesh)
    # Since the text doesn't list exact edges, we create a logical connected structure
    G = nx.Graph()
    nodes = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
    G.add_nodes_from(nodes)
    
    # Hypothesized Connections (A mesh-like structure centering around D/E)
    # A -- B -- C
    # |    |    |
    # D -- E -- F
    # |    |    |
    # G -- H -- (connected back)
    edges = [
        ('A', 'B'), ('B', 'C'),
        ('A', 'D'), ('B', 'E'), ('C', 'F'),
        ('D', 'E'), ('E', 'F'),
        ('D', 'G'), ('E', 'H'),
        ('G', 'H')
    ]
    G.add_edges_from(edges, weight=1)
    
    TEACHER_NODE = 'D'
    REQUESTS_PER_NODE = {'B': 10, 'E': 10} # Equal demand from B and E
    STUDENT_RATE = 0.8
    
    print(f"Topology: {edges}")
    print(f"Teacher Node: {TEACHER_NODE}")
    print(f"Users (Requests): {REQUESTS_PER_NODE}")
    print("-" * 60)

    # 2. Show Dijkstra (Shortest Path) Calculation
    print("\n[PART 1: Dijkstra Shortest Paths]")
    print(f"Calculating paths from User Nodes (B, E) to all candidates...")
    
    # Calculate all-pairs for later use
    all_pairs = dict(nx.all_pairs_dijkstra_path_length(G))
    
    for user in REQUESTS_PER_NODE:
        print(f"  From User {user}: {all_pairs[user]}")

    # 3. Show DAC Calculation (Candidate Evaluation)
    print("\n[PART 2: Calculating Weighted DAC Score]")
    print("Formula: Sum( Distance(Candidate, User) * Requests(User) )")
    
    candidates = []
    
    for candidate in nodes:
        if candidate == TEACHER_NODE:
            continue
            
        print(f"\nAnalyzing Candidate {candidate}:")
        total_dac = 0
        terms = []
        
        for user, req_count in REQUESTS_PER_NODE.items():
            dist = all_pairs[candidate][user]
            val = dist * req_count
            terms.append(f"({dist}*{req_count})")
            total_dac += val
            
        print(f"  Terms: {' + '.join(terms)}")
        print(f"  DAC Score = {total_dac}")
        candidates.append((candidate, total_dac))

    candidates.sort(key=lambda x: x[1])
    print("-" * 40)
    print(f"Sorted Candidates (Best to Worst): {candidates}")
    
    best_nodes = [c[0] for c in candidates[:2]]
    print(f"\n>> SELECTED STUDENTS: {best_nodes}")
    
    # 4. Show Cost Calculation
    print("\n[PART 3: Expected Cost Calculation]")
    print(f"Scenario: Users from B and E sending requests.")
    print(f"Student Models at: {best_nodes}")
    print(f"Teacher at: {TEACHER_NODE}")
    
    total_cost = 0
    
    for user, req_count in REQUESTS_PER_NODE.items():
        print(f"\nUser {user}:")
        # Dist to Teacher
        dist_t = all_pairs[user][TEACHER_NODE]
        
        # Dist to Nearest Student
        dists_s = [all_pairs[user][s] for s in best_nodes]
        dist_s = min(dists_s)
        nearest_s = best_nodes[dists_s.index(dist_s)]
        
        print(f"  - Dist to Teacher ({TEACHER_NODE}): {dist_t}")
        print(f"  - Dist to Nearest Student ({nearest_s}): {dist_s}")
        
        cost_per_req = (dist_s * STUDENT_RATE) + (dist_t * (1 - STUDENT_RATE))
        total_user_cost = cost_per_req * req_count
        
        print(f"  - Cost Formula: ({dist_s} * {STUDENT_RATE}) + ({dist_t} * {1-STUDENT_RATE:.1f}) = {cost_per_req:.2f}")
        print(f"  - Total for {req_count} requests: {total_user_cost:.2f}")
        total_cost += total_user_cost
        
    print("-" * 40)
    print(f"TOTAL NETWORK COST: {total_cost:.2f}")

if __name__ == "__main__":
    show_detailed_calculations()
