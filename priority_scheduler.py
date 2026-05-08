"""
Priority Scheduler for IoT Requests at Student Model Nodes.
Uses a Min-Heap Priority Queue to process requests based on subscription tier.

Priority Queue Order:
  1 (Diamond/CRITICAL) -> Processed First
  5 (Free/LOW)         -> Processed Last
"""

import heapq
import time

class Request:
    """Represents a single IoT device request."""
    def __init__(self, device_id, device_type, subscription, priority_level, weight,
                 node_id, data_size_kb, arrival_time):
        self.device_id = device_id
        self.device_type = device_type
        self.subscription = subscription
        self.priority_level = priority_level   # 1=Diamond, 5=Free
        self.weight = weight
        self.node_id = node_id
        self.data_size_kb = data_size_kb
        self.arrival_time = arrival_time
        self.start_time = None
        self.finish_time = None

    def __lt__(self, other):
        """Min-heap comparison: lower priority_level = higher urgency = served first."""
        return self.priority_level < other.priority_level

    def wait_time(self):
        if self.start_time is None:
            return None
        return self.start_time - self.arrival_time

    def __repr__(self):
        return (f"Request({self.device_id}, {self.subscription}, "
                f"priority={self.priority_level}, data={self.data_size_kb}KB)")


class PriorityScheduler:
    """
    Simulates a Priority-based request scheduler at a student model node.
    Requests are served in priority order (Diamond first, Free last).
    """

    PROCESSING_RATE_KB_PER_SEC = 500  # Model processes 500 KB/sec

    def __init__(self, node_id):
        self.node_id = node_id
        self.queue = []         # Min-heap
        self.processed = []     # List of completed requests

    def enqueue(self, request):
        """Add request to the priority queue."""
        heapq.heappush(self.queue, request)

    def process_all(self):
        """
        Drain the queue in priority order.
        Simulates sequential processing.
        """
        current_time = 0.0
        
        while self.queue:
            request = heapq.heappop(self.queue)
            
            # Start processing
            request.start_time = max(current_time, request.arrival_time)
            
            # Processing time based on data size
            processing_time = request.data_size_kb / self.PROCESSING_RATE_KB_PER_SEC
            request.finish_time = request.start_time + processing_time
            
            current_time = request.finish_time
            self.processed.append(request)

    def get_stats(self):
        """Returns per-subscription statistics."""
        from collections import defaultdict
        
        tier_stats = defaultdict(lambda: {"count": 0, "total_wait": 0.0, "total_process": 0.0})
        
        for req in self.processed:
            tier = req.subscription
            tier_stats[tier]["count"] += 1
            tier_stats[tier]["total_wait"] += req.wait_time() or 0
            tier_stats[tier]["total_process"] += (req.finish_time - req.start_time)
        
        results = {}
        for tier, stats in tier_stats.items():
            n = stats["count"]
            results[tier] = {
                "count": n,
                "avg_wait_sec": round(stats["total_wait"] / n, 4) if n > 0 else 0,
                "avg_process_sec": round(stats["total_process"] / n, 4) if n > 0 else 0,
            }
        
        return results
