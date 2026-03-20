from ml_engine.root_cause.dependency_graph import DependencyGraph

def test_impact_levels():
    dg = DependencyGraph()
    
    # Graph structure:
    # gateway-service: []
    # user-service: ["gateway-service"]
    # payment-service: ["gateway-service"]
    # (A -> B means B depends on A)
    
    # If gateway-service is root cause:
    levels = dg.get_impact_levels("gateway-service")
    print(f"Levels for gateway-service: {levels}")
    # Level 0: gateway-service
    # Level 1: user-service, payment-service
    assert levels["gateway-service"] == 0
    assert levels["user-service"] == 1
    assert levels["payment-service"] == 1
    assert len(levels) == 3
    
    # If payment-service is root cause:
    levels = dg.get_impact_levels("payment-service")
    print(f"Levels for payment-service: {levels}")
    # Level 0: payment-service
    assert levels["payment-service"] == 0
    assert len(levels) == 1
    
    # Test transitive (add a fake dependency for testing if possible, 
    # but let's stick to existing for now or mock it)
    dg.graph["order-service"] = ["payment-service"]
    levels = dg.get_impact_levels("gateway-service")
    print(f"Levels for gateway-service (with order-service): {levels}")
    # Level 0: gateway-service
    # Level 1: user-service, payment-service
    # Level 2: order-service
    assert levels["order-service"] == 2
    
    print("Impact levels tests passed!")

if __name__ == "__main__":
    test_impact_levels()
