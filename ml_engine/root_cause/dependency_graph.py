from collections import deque
import yaml
import os

RCA_DIR = os.path.dirname(os.path.abspath(__file__))
YAML_PATH = os.path.join(RCA_DIR, "dependencies.yaml")

class DependencyGraph:

    def __init__(self):
        self.graph = {}
        self.load_from_yaml()

    def load_from_yaml(self):
        """
        Load dependency graph from dependencies.yaml
        """
        if os.path.exists(YAML_PATH):
            try:
                with open(YAML_PATH, 'r') as f:
                    data = yaml.safe_load(f)
                    if isinstance(data, dict):
                        self.graph = data
                        print(f"✅ Loaded dependency graph from {YAML_PATH}")
                        return
            except Exception as e:
                print(f"❌ Error loading YAML: {e}")
        
        # Fallback to defaults
        print("⚠ Using default hardcoded dependency graph")
        self.graph = {
            "gateway-service": ["user-service", "payment-service"],
            "user-service": [],
            "payment-service": [],
        }

    def reload(self):
        self.load_from_yaml()

    def get_dependencies(self):
        return self.graph

    def get_impact_levels(self, root_cause):
        """
        Find all services impacted by root_cause.
        Impact spreads from a service to anything that DEPENDS on it.
        """
        levels = {}
        queue = deque([(root_cause, 0)])

        while queue:
            current, level = queue.popleft()
            if current in levels:
                continue
            levels[current] = level

            # Traverse to all services that depend on 'current'
            for service, dependencies in self.graph.items():
                if current in dependencies and service not in levels:
                    queue.append((service, level + 1))

        return levels

    def calculate_blast_radius(self, root_cause):
        return len(self.get_impact_levels(root_cause))
