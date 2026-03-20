from ml_engine.root_cause.dependency_graph import DependencyGraph

def test_graph():
    dg = DependencyGraph()
    
    # Test 1: Leaf service (payment-service)
    # payment-service depends on nothing in this graph structure?
    # Actually, user-service depends on gateway-service.
    # So if gateway fails, user fails.
    
    # Let's see what the graph says:
    # gateway-service: []
    # user-service: [gateway-service]
    # payment-service: [gateway-service]
    
    # If gateway-service fails (the dependency), then user and payment are impacted.
    impacted_gateway = dg.get_impacted_services("gateway-service")
    print(f"Impacted by gateway-service: {impacted_gateway}")
    # Expected: [gateway-service, user-service, payment-service]
    assert len(impacted_gateway) == 3
    
    impacted_payment = dg.get_impacted_services("payment-service")
    print(f"Impacted by payment-service: {impacted_payment}")
    # Expected: [payment-service]
    assert len(impacted_payment) == 1
    
    print("DependencyGraph tests passed!")

if __name__ == "__main__":
    test_graph()
