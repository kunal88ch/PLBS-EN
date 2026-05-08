from network_env import EdgeNetwork
from algorithms import ModelPlacement
import matplotlib.pyplot as plt
import numpy as np
import random

def run_simulation():
    # Simulation Parameters from Paper
    network_sizes = [20, 40, 60, 80]
    k_values = [3, 6, 9, 12]
    num_iterations = 30  # Minimum 30 runs per experiment
    student_rate = 0.8
    
    print(f"Starting Simulation: {num_iterations} iterations per configuration.", flush=True)
    
    for size in network_sizes:
        print(f"\n=== Simulating Network Size: {size} Nodes ===", flush=True)
        
        # Store average costs for each k
        avg_costs = {
            'ACF-SMP': [],
            'R-SMP': [],
            'CPF-SMP': [],
            'DF-SMP': []
        }
        
        for k in k_values:
            # Temporary lists to store results for this k across iterations
            iter_costs = {
                'ACF-SMP': [],
                'R-SMP': [],
                'CPF-SMP': [],
                'DF-SMP': []
            }
            
            print(f"  Running k={k}...", end=" ", flush=True)
            
            for i in range(num_iterations):
                # 1. Generate NEW random network for each iteration
                net = EdgeNetwork(num_nodes=size, connectivity_prob=0.2)
                
                # 2. Place Teacher Randomly
                nodes = net.get_nodes()
                teacher_node = random.choice(nodes)
                net.teacher_node = teacher_node
                
                placement = ModelPlacement(net)
                
                # 3. Run Algorithms
                _, cost_acf = placement.run_acf_smp(k, teacher_node, rate=student_rate)
                _, cost_random = placement.run_random(k, teacher_node, rate=student_rate)
                _, cost_cpf = placement.run_cpf_smp(k, teacher_node, rate=student_rate)
                _, cost_df = placement.run_df_smp(k, teacher_node, rate=student_rate)
                
                # Store results
                iter_costs['ACF-SMP'].append(cost_acf)
                iter_costs['R-SMP'].append(cost_random)
                iter_costs['CPF-SMP'].append(cost_cpf)
                iter_costs['DF-SMP'].append(cost_df)
            
            # Compute averages
            for algo in avg_costs:
                avg_val = np.mean(iter_costs[algo])
                avg_costs[algo].append(avg_val)
            
            # Calculate % Improvement of ACF vs Random
            acf_val = avg_costs['ACF-SMP'][-1]
            random_val = avg_costs['R-SMP'][-1]
            improvement = ((random_val - acf_val) / random_val) * 100
            
            print(f"Avg Costs: ACF={acf_val:.1f}, R={random_val:.1f} (Improv: {improvement:.2f}%)", flush=True)

        # Visualization for this Network Size
        plt.figure(figsize=(10, 6))
        
        # Plot curves
        plt.plot(k_values, avg_costs['ACF-SMP'], marker='o', label='ACF-SMP', color='red', linewidth=2)
        plt.plot(k_values, avg_costs['R-SMP'], marker='s', label='R-SMP (Random)', color='blue', linestyle='--')
        plt.plot(k_values, avg_costs['CPF-SMP'], marker='^', label='CPF-SMP (Compute)', color='orange', linestyle='-.')
        plt.plot(k_values, avg_costs['DF-SMP'], marker='x', label='DF-SMP (Degree)', color='gray', linestyle=':')
        
        plt.xlabel('Number of Student Models (k)')
        plt.ylabel('Average Expected Access Cost')
        plt.title(f'Cost Optimization Comparison (N={size})')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.xticks(k_values)
        
        filename = f'result_plot_{size}_nodes.png'
        plt.savefig(filename)
        print(f"  Saved plot: {filename}", flush=True)
        plt.close()

if __name__ == "__main__":
    run_simulation()
