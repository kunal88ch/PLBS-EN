from network_env import EdgeNetwork
from algorithms import ModelPlacement
import random

# ==========================================
# USER SETTINGS (EDIT THESE)
# ==========================================
NUM_NODES = 5               # Number of nodes
NUM_STUDENT_MODELS = 2      # Number of student models
TEACHER_NODE = 0            # Teacher location
STUDENT_RATE = 0.8          # Probability student succeeds (80%)
REQUESTS_PER_NODE = {       # Total requests to simulate from each node
    0: 2,                   # Just a few for demo purposes
    1: 2,
    2: 1,
    3: 1,
    4: 3
}
# ==========================================

def run_real_time_simulation():
    print(f"--- Running Real-Time Request Simulation ---")
    
    # 1. Setup Network & Placement
    net = EdgeNetwork(num_nodes=NUM_NODES, connectivity_prob=0.8)
    if TEACHER_NODE not in net.get_nodes():
        print(f"Error: Teacher Node {TEACHER_NODE} not in graph.")
        return
        
    placement = ModelPlacement(net)
    
    # Use Weighted ACF to select optimal student locations
    students, _ = placement.run_acf_smp(NUM_STUDENT_MODELS, TEACHER_NODE, rate=STUDENT_RATE, request_weights=REQUESTS_PER_NODE)
    
    print(f"Teacher Located at: {TEACHER_NODE}")
    print(f"Student Models Placed at: {students}")
    print("-" * 60)
    print(f"{'Req ID':<8} | {'Source':<6} | {'Nearest Student':<15} | {'Outcome':<10} | {'Routing Path':<15}")
    print("-" * 60)
    
    total_hops_cost = 0
    req_id = 1
    
    # 2. Simulate Individual Requests
    for source_node, count in REQUESTS_PER_NODE.items():
        if source_node not in net.get_nodes(): continue
        
        for i in range(count):
            # A. Find Nearest Student Model
            dists = [(s, net.shortest_path_length(source_node, s)) for s in students]
            nearest_student, dist_student = min(dists, key=lambda x: x[1])
            
            # B. Simulate Processing (Coin Flip)
            # If random number < rate (0.8), student succeeds. Else, go to teacher.
            is_success = random.random() < STUDENT_RATE
            
            if is_success:
                outcome = "SUCCESS"
                cost = dist_student
                path = f"{source_node} -> Student({nearest_student})"
            else:
                outcome = "FAILED"
                # Fallback to Teacher
                dist_teacher = net.shortest_path_length(source_node, TEACHER_NODE)
                cost = dist_teacher
                path = f"{source_node} -> Teacher({TEACHER_NODE})"
            
            print(f"Req #{req_id:<3} | {source_node:<6} | {str(nearest_student) + ' (' + str(dist_student) + ' hops)':<15} | {outcome:<10} | {path:<15}")
            
            total_hops_cost += cost
            req_id += 1
            
    print("-" * 60)
    print(f"Total Realized Cost (Sum of Hops): {total_hops_cost}")
    print(f"Note: 'FAILED' means request was too complex for Student Model and went to Teacher.")

if __name__ == "__main__":
    run_real_time_simulation()
