from network_env import EdgeNetwork
from algorithms import ModelPlacement
import random

# ==========================================
# USER SETTINGS (EDIT THESE)
# ==========================================
NUM_NODES = 50               # Number of nodes in the network
NUM_STUDENT_MODELS = 5      # Number of student models to place (k)
REQUESTS_PER_NODE = {       # Requests generating from each node (Node ID: Count)
    0: 50,                  # Node 0 generates 50 requests
    1: 20,                  # Node 1 generates 20 requests
    2: 10,
    3: 5,
    4: 100,
    5: 10,
    6: 5,
    7: 10,
    8: 5,
    9: 10,              
    10: 10,
    11: 10,
    12: 10,
    13: 10,
    14: 10,
    15: 10,
    16: 10,
    17: 10,
    18: 10,
    19: 10,
    20: 10,
    21: 10,
    22: 10,
    23: 10,
    24: 10,
    25: 10,
    26: 10,
    27: 10,
    28: 10,
    29: 10,
    30: 10,
    31: 10,
    32: 10,
    33: 10,
    34: 10,
    35: 10,
    36: 10,
    37: 10,
    38: 10,
    39: 10,
    40: 10,
    41: 10,
    42: 10,
    43: 10,
    44: 10,
    45: 10,
    46: 10,
    47: 10,
    48: 10,
    49: 10              # Node 4 generates 100 requests
}
# If a node is missing from the dict, it defaults to 1 request.

TEACHER_NODE = 0            # Which node holds the Teacher Model
STUDENT_RATE = 0.8          # Probability student model handles request
# ==========================================

def run_custom_experiment():
    print(f"--- Running Custom Experiment ---")
    print(f"Nodes: {NUM_NODES}")
    print(f"Student Models (k): {NUM_STUDENT_MODELS}")
    print(f"Teacher Node: {TEACHER_NODE}")
    
    # 1. Create Network
    net = EdgeNetwork(num_nodes=NUM_NODES, connectivity_prob=0.15) # Higher prob for small graph to stay connected
    print(f"Network created with {len(net.get_nodes())} nodes.")
    
    # Check if teacher node exists
    if TEACHER_NODE not in net.get_nodes():
        print(f"Error: Teacher Node {TEACHER_NODE} not in graph.")
        return

    # 2. Initialize Algorithm
    placement = ModelPlacement(net)
    
    # 3. Run Algorithms with Custom Requests
    print("\nRunning Algorithms...")
    
    # --- SHOW THE MATH (Step-by-Step Selection) ---
    print("\n[Step 1: Calculate Weighted DAC for All Candidates]")
    print(f"Goal: Find nodes with smallest 'Average Weighted Distance' to all users.")
    print(f"{'Node':<6} | {'Weighted DAC Score':<20} | {'Status'}")
    print("-" * 50)
    
    # Manually calculate scores to show the user
    candidates = []
    for node in net.get_nodes():
        if node == TEACHER_NODE:
            print(f"{node:<6} | {'---':<20} | {'Teacher (Excluded)'}")
            continue
            
        # This calls the SAME function the algorithm uses
        dac = placement.calculate_dac(node, request_weights=REQUESTS_PER_NODE)
        candidates.append((node, dac))
    
    # Sort to show winners
    candidates.sort(key=lambda x: x[1])
    
    # Print sorted candidates
    for i, (node, score) in enumerate(candidates):
        status = "SELECTED" if i < NUM_STUDENT_MODELS else ""
        print(f"{node:<6} | {score:<20.2f} | {status}")
    print("-" * 50)
    print(f"Algorithm selects top {NUM_STUDENT_MODELS} nodes with lowest scores.\n")
    # -----------------------------------------------

    # ACF-SMP (Now Weighted)
    # We pass request_weights so it calculates Weighted DAC, optimizing for high-traffic nodes.
    students, weighted_cost = placement.run_acf_smp(NUM_STUDENT_MODELS, TEACHER_NODE, rate=STUDENT_RATE, request_weights=REQUESTS_PER_NODE)
    
    print(f"\n[ACF-SMP Weighted Placement]")
    print(f"Selected Nodes: {students}")
    print(f"Weighted Total Cost: {weighted_cost:.2f}")
    
    print("\n--- Detailed Breakdown ---")
    print(f"{'User Node':<10} | {'Requests':<10} | {'Nearest Model':<15} | {'Dist (Hops)':<12} | {'Cost Contrib':<12}")
    print("-" * 75)
    
    # Analyze cost per node for verification
    nodes = net.get_nodes()
    total_check = 0
    
    for user in nodes:
        # Check nearest student
        dists = [(s, net.shortest_path_length(user, s)) for s in students]
        nearest_student, dist_student = min(dists, key=lambda x: x[1])
        
        # Check teacher
        dist_teacher = net.shortest_path_length(user, TEACHER_NODE)
        
        # Expected Cost per Request
        expected_cost_per_req = (dist_student * STUDENT_RATE) + (dist_teacher * (1 - STUDENT_RATE))
        
        # Weight
        requests = REQUESTS_PER_NODE.get(user, 1)
        total_node_cost = expected_cost_per_req * requests
        total_check += total_node_cost
        
        print(f"{user:<10} | {requests:<10} | {str(nearest_student) + ' (' + str(dist_student) + ')':<15} | {dist_student:<12} | {total_node_cost:.2f}")

    print("-" * 75)
    print(f"Total Checked Cost: {total_check:.2f}")
    
    # Random Placement Comparison
    print(f"\n[Random Placement Comparison]")
    r_students, _ = placement.run_random(NUM_STUDENT_MODELS, TEACHER_NODE, rate=STUDENT_RATE)
    # We must calculate cost manually to apply weights for random too
    r_weighted_cost = placement.calculate_total_cost(r_students, TEACHER_NODE, STUDENT_RATE, request_weights=REQUESTS_PER_NODE)
    
    print(f"Selected Nodes: {r_students}")
    print(f"Weighted Total Cost: {r_weighted_cost:.2f}")

    # Visualize
    net.visualize(student_nodes=students, teacher_node=TEACHER_NODE, title="Custom Scenario: ACF-SMP")

if __name__ == "__main__":
    run_custom_experiment()
