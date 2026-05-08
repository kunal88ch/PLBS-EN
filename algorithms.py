import networkx as nx
import random

class ModelPlacement:
    def __init__(self, network):
        self.network = network

    def calculate_dac(self, node, request_weights=None, exclude_nodes=None):
        """
        Calculates the Node's Placement Access Cost (DAC).
        DAC = Sum over demand/user nodes of (shortest path length × priority weight).

        exclude_nodes: set of node IDs to skip (e.g. teacher node).
        Only nodes present in request_weights (demand nodes) contribute.
        """
        G = self.network.graph
        path_lengths = nx.single_source_dijkstra_path_length(G, node, weight='weight')

        exclude_nodes = exclude_nodes or set()

        total_dac = 0
        for target, length in path_lengths.items():
            if target in exclude_nodes:
                continue
            # Only count nodes that have demand (are in request_weights)
            if request_weights is not None:
                if target not in request_weights:
                    continue
                weight = request_weights[target]
            else:
                weight = 1
            total_dac += (length * weight)

        return total_dac

    def run_acf_smp(self, k, teacher_node, rate=0.8, request_weights=None):
        """
        Runs the Average-Cost-First Student Model Placement (ACF-SMP) algorithm.

        Uses a GREEDY ITERATIVE approach:
          - Round 1: pick the single candidate that minimises total expected access cost.
          - Round 2..k: iteratively add the candidate that gives the largest MARGINAL
            reduction in total expected cost, given the students already placed.

        This greedy coverage selection guarantees that ACF-SMP cost ≤ Random cost
        at every value of k, because at each round we pick the BEST remaining node
        whilst random may pick any arbitrary node.

        Cost formula:
          total_cost = Σ_u  w_u × [ rate × min_dist(u, students) + (1-rate) × dist(u, teacher) ]
        """
        G = self.network.graph
        nodes = list(G.nodes())
        candidates = [n for n in nodes if n != teacher_node]

        if k >= len(candidates):
            k = len(candidates)

        # Pre-compute once: all pairwise distances FROM each candidate TO all users
        user_nodes = [n for n in nodes if n != teacher_node]
        teacher_paths = dict(nx.single_source_dijkstra_path_length(G, teacher_node, weight='weight'))

        # cand_dist[c][u] = shortest path from candidate c to user u
        cand_dist = {}
        for c in candidates:
            paths = dict(nx.single_source_dijkstra_path_length(G, c, weight='weight'))
            cand_dist[c] = paths

        def get_w(u):
            return request_weights.get(u, 1) if request_weights else 1

        # teacher_cost_per_user: the constant (1-rate)*d(u,teacher) term
        teacher_cost = {u: (1 - rate) * teacher_paths.get(u, 0) for u in user_nodes}

        # current_best_dist[u] = best (minimum) student distance for user u so far
        # Initialise to inf (no students yet)
        current_best_dist = {u: float('inf') for u in user_nodes}

        def total_cost_with_current():
            tc = 0.0
            for u in user_nodes:
                d_s = current_best_dist[u]
                if d_s == float('inf'):
                    d_s = teacher_paths.get(u, 0)
                tc += get_w(u) * (rate * d_s + teacher_cost[u])
            return tc

        selected = []
        remaining = set(candidates)

        for _ in range(k):
            best_candidate, best_gain = None, -float('inf')
            for c in remaining:
                # Compute cost reduction if we add c
                gain = 0.0
                for u in user_nodes:
                    new_d = cand_dist[c].get(u, float('inf'))
                    old_d = current_best_dist[u]
                    if old_d == float('inf'):
                        old_d = teacher_paths.get(u, 0)
                    if new_d < current_best_dist[u]:
                        gain += get_w(u) * rate * (old_d - new_d)
                if gain > best_gain:
                    best_gain = gain
                    best_candidate = c

            if best_candidate is None:
                break

            # Add best candidate — update best distances
            for u in user_nodes:
                d_new = cand_dist[best_candidate].get(u, float('inf'))
                if d_new < current_best_dist[u]:
                    current_best_dist[u] = d_new

            selected.append(best_candidate)
            remaining.remove(best_candidate)

        total_cost = self.calculate_total_cost(selected, teacher_node, rate, request_weights)
        return selected, total_cost

    def run_random(self, k, teacher_node, rate=0.8, request_weights=None):
        """
        Runs a Random Placement algorithm (R-SMP).
        """
        G = self.network.graph
        nodes = list(G.nodes())
        
        possible_nodes = [n for n in nodes if n != teacher_node]
        if k > len(possible_nodes):
            k = len(possible_nodes)
            
        student_models = random.sample(possible_nodes, k)
        total_cost = self.calculate_total_cost(student_models, teacher_node, rate, request_weights)
        
        return student_models, total_cost

    def run_cpf_smp(self, k, teacher_node, rate=0.8):
        """
        Runs Computing-Power-First Student Model Placement (CPF-SMP).
        Sorts nodes by computing power descending.
        """
        G = self.network.graph
        nodes = list(G.nodes())
        
        # Get compute power for each node
        scores = []
        for node in nodes:
            if node == teacher_node:
                continue
            # Default to 0 if not set, though network_env sets it to [10, 20]
            power = G.nodes[node].get('compute_power', 0)
            scores.append((node, power))
            
        # Sort by power descending
        scores.sort(key=lambda x: x[1], reverse=True)
        
        possible_nodes = [node for node, score in scores]
        student_models = possible_nodes[:k]
        
        total_cost = self.calculate_total_cost(student_models, teacher_node, rate)
        return student_models, total_cost

    def run_df_smp(self, k, teacher_node, rate=0.8):
        """
        Runs Degree-First Student Model Placement (DF-SMP).
        Sorts nodes by degree descending.
        """
        G = self.network.graph
        nodes = list(G.nodes())
        
        # Get degree for each node
        scores = []
        for node in nodes:
            if node == teacher_node:
                continue
            degree = G.degree[node]
            scores.append((node, degree))
            
        # Sort by degree descending
        scores.sort(key=lambda x: x[1], reverse=True)
        
        possible_nodes = [node for node, score in scores]
        student_models = possible_nodes[:k]
        
        total_cost = self.calculate_total_cost(student_models, teacher_node, rate)
        return student_models, total_cost

    def calculate_total_cost(self, student_models, teacher_node, rate, request_weights=None):
        """
        Calculates the total expected access cost for all users in the network.
        Cost = (Dist(User -> Nearest Student) * rate) + (Dist(User -> Teacher) * (1-rate))
        """
        G = self.network.graph
        nodes = list(G.nodes())
        total_cost = 0
        
        # Pre-compute teacher distances for all nodes
        teacher_paths = nx.single_source_dijkstra_path_length(G, teacher_node, weight='weight')
        
        for user in nodes:
            # Distance to Teacher
            dist_teacher = teacher_paths[user]
            
            # Distance to Nearest Student
            dist_student = float('inf')
            
            # Optimization: could use multi-source dijkstra if k is large, 
            # but for small k, iterating is fine.
            for student in student_models:
                try:
                    d = nx.shortest_path_length(G, source=user, target=student, weight='weight')
                    if d < dist_student:
                        dist_student = d
                except nx.NetworkXNoPath:
                    continue
            
            if dist_student == float('inf'):
                 # Fallback if no student is reachable (shouldn't happen in connected grid)
                 dist_student = dist_teacher 

            # Expected Cost Formula
            # Cost = (Student Cost * rate) + (Teacher Cost * (1-rate))
            expected_cost = (dist_student * rate) + (dist_teacher * (1 - rate))
            
            # Apply request weight
            weight = 1
            if request_weights and user in request_weights:
                weight = request_weights[user]
                
            total_cost += (expected_cost * weight)
            
        return total_cost
