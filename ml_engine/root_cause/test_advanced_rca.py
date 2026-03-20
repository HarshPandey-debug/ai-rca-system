import sys
import os
from ml_engine.root_cause.dependency_graph import DependencyGraph

def test_advanced_rca():
    dg = DependencyGraph()
    # Mock some anomalies
    anomalies = {
        "gateway-service": {"anomaly": True, "score": 0.8},
        "user-service": {"anomaly": True, "score": 0.9},
        "payment-service": {"anomaly": False, "score": 0.1},
    }
    anomalous_services = ["gateway-service", "user-service"]
    
    # In rca_engine.py logic (manually testing resolve_root_cause strategy)
    # gateway-service explains user-service
    # user-service explains nothing
    
    impact_counts = {}
    for service in anomalous_services:
        impacted_levels = dg.get_impact_levels(service)
        print(f"DEBUG: {service} impacts these nodes: {list(impacted_levels.keys())}")
        other_anomalous_impacted = [
            s for s in impacted_levels.keys()
            if s in anomalous_services and s != service
        ]
        impact_counts[service] = len(other_anomalous_impacted)
    
    print(f"Final impact counts: {impact_counts}")
    # user-service explains gateway-service (1 impact)
    # gateway-service explains nothing (0 impact)
    assert impact_counts["user-service"] == 1
    assert impact_counts["gateway-service"] == 0
    
    # Blame should be user-service
    winner = max(anomalous_services, key=lambda s: (impact_counts[s], anomalies[s]["score"]))
    print(f"Winner: {winner}")
    assert winner == "user-service"
    
    print("Advanced RCA logic (Ancestor Blame) passed!")

if __name__ == "__main__":
    test_advanced_rca()
