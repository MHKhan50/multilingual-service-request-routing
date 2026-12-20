from civicbridge_agentbench.benchmark import run_benchmark


def test_benchmark_is_deterministic_and_complete():
    first = run_benchmark()
    second = run_benchmark()
    assert first == second
    assert first["cases"] == 5
    assert 0.0 <= first["topic_accuracy"] <= 1.0
