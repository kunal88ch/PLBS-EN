import networkx as nx
import matplotlib.pyplot as plt
import random

class EdgeNetwork:
    def __init__(self, num_nodes=30, connectivity_prob=0.2):
        self.num_nodes = num_nodes
        self.graph = self._create_random_mesh_topology(connectivity_prob)
        self.teacher_node = 0  # Default teacher at node 0
        
    def _create_random_mesh_topology(self, prob):
        """
        Creates a random mesh topology (connected graph).
        Paper settings:
        - Nodes: 20, 40, 60, 80
        - Computing Power: [10, 20]
        - Link Bandwidth: [1, 20]
        """
        attempt = 0
        while True:
            attempt += 1
            if attempt % 100 == 0:
                print(f"Generating topology iteration {attempt}...", flush=True)
            # Use Erdos-Renyi for random mesh, ensuring connectivity
            G = nx.erdos_renyi_graph(self.num_nodes, prob)
            if nx.is_connected(G):
                break
        
        # Add Node Attributes (Computing Power)
        for i in G.nodes():
            G.nodes[i]['compute_power'] = random.randint(10, 20)
            
        # Add Edge Attributes (Bandwidth)
        for u, v in G.edges():
            G.edges[u, v]['weight'] = random.randint(1, 20) # Using bandwidth as weight/cost
            
        return G

    def get_nodes(self):
        return list(self.graph.nodes())
    
    def shortest_path_length(self, source, target):
        return nx.shortest_path_length(self.graph, source=source, target=target, weight='weight')
        
    def all_pairs_shortest_paths(self):
        """Returns a generator of all shortest path lengths."""
        return nx.all_pairs_dijkstra_path_length(self.graph, weight='weight')

    def visualize(self, student_nodes=[], teacher_node=None, title="Edge Network Topology"):
        """Visualizes the network topology."""
        if teacher_node is None:
            teacher_node = self.teacher_node
            
        pos = nx.spring_layout(self.graph, seed=42)  # Use spring layout for mesh
        
        plt.figure(figsize=(8, 8))
        
        # Draw all nodes
        nx.draw_networkx_nodes(self.graph, pos, node_color='lightblue', node_size=300, label='Client Nodes')
        
        # Draw Teacher Node
        nx.draw_networkx_nodes(self.graph, pos, nodelist=[teacher_node], node_color='red', node_size=500, label='Teacher Model')
        
        # Draw Student Nodes
        if student_nodes:
            nx.draw_networkx_nodes(self.graph, pos, nodelist=student_nodes, node_color='green', node_size=400, label='Student Models')
            
        # Draw Edges
        nx.draw_networkx_edges(self.graph, pos, alpha=0.3)
        
        plt.title(title)
        plt.legend()
        plt.grid(False)
        plt.axis('off')
        plt.show()

if __name__ == "__main__":
    # Test the class (uses default params you set above)
    net = EdgeNetwork()
    print(f"Network created with {len(net.get_nodes())} nodes.")
    # net.visualize() # Uncomment to see plot
