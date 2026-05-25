"""Performance benchmark tests for referral-pathfinder algorithms."""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.graph.loader import load_graph
from src.algorithms.multi_constraint import multi_constraint_dijkstra
from src.algorithms.pathfinding import dijkstra_single_constraint, a_star_search


def benchmark_multi_constraint_dijkstra(graph, source_id: str, target_id: str, weights: dict, iterations: int = 100):
    """Measure average execution time for multi_constraint_dijkstra.

    Args:
        graph: MedicalAllianceGraph instance.
        source_id: Source hospital ID.
        target_id: Target hospital ID.
        weights: Constraint weights dictionary.
        iterations: Number of iterations to run.

    Returns:
        Dictionary with benchmark results.
    """
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        result = multi_constraint_dijkstra(graph, source_id, target_id, weights)
        elapsed = time.perf_counter() - start
        times.append(elapsed * 1000)  # Convert to ms

    avg_time = sum(times) / len(times)
    min_time = min(times)
    max_time = max(times)

    return {
        "iterations": iterations,
        "avg_ms": round(avg_time, 3),
        "min_ms": round(min_time, 3),
        "max_ms": round(max_time, 3),
        "paths_found": len(result),
    }


def benchmark_dijkstra(graph, source_id: str, target_id: str, weight_attr: str = "distance_km", iterations: int = 100):
    """Measure average execution time for dijkstra_single_constraint.

    Args:
        graph: MedicalAllianceGraph instance.
        source_id: Source hospital ID.
        target_id: Target hospital ID.
        weight_attr: Weight attribute to use.
        iterations: Number of iterations to run.

    Returns:
        Dictionary with benchmark results.
    """
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        result = dijkstra_single_constraint(graph, source_id, target_id, weight_attr)
        elapsed = time.perf_counter() - start
        times.append(elapsed * 1000)  # Convert to ms

    avg_time = sum(times) / len(times)
    min_time = min(times)
    max_time = max(times)

    return {
        "iterations": iterations,
        "avg_ms": round(avg_time, 3),
        "min_ms": round(min_time, 3),
        "max_ms": round(max_time, 3),
        "path_length": len(result[0]) if result[0] else 0,
    }


def benchmark_a_star(graph, source_id: str, target_id: str, iterations: int = 100):
    """Measure average execution time for a_star_search.

    Args:
        graph: MedicalAllianceGraph instance.
        source_id: Source hospital ID.
        target_id: Target hospital ID.
        iterations: Number of iterations to run.

    Returns:
        Dictionary with benchmark results.
    """
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        result = a_star_search(graph, source_id, target_id)
        elapsed = time.perf_counter() - start
        times.append(elapsed * 1000)  # Convert to ms

    avg_time = sum(times) / len(times)
    min_time = min(times)
    max_time = max(times)

    return {
        "iterations": iterations,
        "avg_ms": round(avg_time, 3),
        "min_ms": round(min_time, 3),
        "max_ms": round(max_time, 3),
        "path_length": len(result[0]) if result[0] else 0,
    }


def benchmark_graph_loading(data_path: Path, iterations: int = 10):
    """Measure average graph loading time.

    Args:
        data_path: Path to mock data JSON file.
        iterations: Number of iterations to run.

    Returns:
        Dictionary with benchmark results.
    """
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        graph = load_graph(str(data_path))
        elapsed = time.perf_counter() - start
        times.append(elapsed * 1000)  # Convert to ms

    avg_time = sum(times) / len(times)
    min_time = min(times)
    max_time = max(times)

    return {
        "iterations": iterations,
        "avg_ms": round(avg_time, 3),
        "min_ms": round(min_time, 3),
        "max_ms": round(max_time, 3),
        "hospitals": len(graph.hospitals),
        "edges": len(graph.edges),
    }


def run_all_benchmarks():
    """Run all benchmarks and print results."""
    # Setup paths
    project_root = Path(__file__).parent.parent
    data_path = project_root / "data" / "mock_alliance_data.json"

    print("=" * 60)
    print("referral-pathfinder 性能基准测试")
    print("=" * 60)

    # Benchmark graph loading
    print("\n[1] 图加载性能")
    print("-" * 40)
    load_result = benchmark_graph_loading(data_path)
    print(f"  平均耗时: {load_result['avg_ms']} ms")
    print(f"  最小耗时: {load_result['min_ms']} ms")
    print(f"  最大耗时: {load_result['max_ms']} ms")
    print(f"  医院数量: {load_result['hospitals']}")
    print(f"  边数量: {load_result['edges']}")

    load_passed = load_result["avg_ms"] < 500
    print(f"  结果: {'✓ PASS' if load_passed else '✗ FAIL'} (目标: <500ms)")

    # Load graph once for pathfinding benchmarks
    graph = load_graph(str(data_path))
    hospitals = list(graph.hospitals.keys())

    # Use realistic hospital IDs from mock data
    source_id = "hospital_001"
    target_id = "hospital_007" if "hospital_007" in hospitals else hospitals[-1]

    default_weights = {
        "distance": 0.3,
        "bed_availability": 0.4,
        "specialty_match": 0.2,
        "insurance": 0.1,
    }

    # Benchmark Dijkstra
    print("\n[2] Dijkstra 单约束路径搜索")
    print("-" * 40)
    dijkstra_result = benchmark_dijkstra(graph, source_id, target_id, "distance_km")
    print(f"  平均耗时: {dijkstra_result['avg_ms']} ms")
    print(f"  最小耗时: {dijkstra_result['min_ms']} ms")
    print(f"  最大耗时: {dijkstra_result['max_ms']} ms")
    print(f"  路径长度: {dijkstra_result['path_length']} 节点")

    dijkstra_passed = dijkstra_result["avg_ms"] < 100
    print(f"  结果: {'✓ PASS' if dijkstra_passed else '✗ FAIL'} (目标: <100ms)")

    # Benchmark A*
    print("\n[3] A* 路径搜索")
    print("-" * 40)
    a_star_result = benchmark_a_star(graph, source_id, target_id)
    print(f"  平均耗时: {a_star_result['avg_ms']} ms")
    print(f"  最小耗时: {a_star_result['min_ms']} ms")
    print(f"  最大耗时: {a_star_result['max_ms']} ms")
    print(f"  路径长度: {a_star_result['path_length']} 节点")

    a_star_passed = a_star_result["avg_ms"] < 100
    print(f"  结果: {'✓ PASS' if a_star_passed else '✗ FAIL'} (目标: <100ms)")

    # Benchmark multi-constraint Dijkstra
    print("\n[4] 多约束加权路径搜索 (top-3)")
    print("-" * 40)
    multi_result = benchmark_multi_constraint_dijkstra(graph, source_id, target_id, default_weights)
    print(f"  平均耗时: {multi_result['avg_ms']} ms")
    print(f"  最小耗时: {multi_result['min_ms']} ms")
    print(f"  最大耗时: {multi_result['max_ms']} ms")
    print(f"  返回路径数: {multi_result['paths_found']}")

    multi_passed = multi_result["avg_ms"] < 100
    print(f"  结果: {'✓ PASS' if multi_passed else '✗ FAIL'} (目标: <100ms)")

    # Summary
    print("\n" + "=" * 60)
    print("基准测试总结")
    print("=" * 60)

    all_passed = load_passed and dijkstra_passed and a_star_passed and multi_passed
    if all_passed:
        print("✓ 所有基准测试通过")
        print("  在 mock 数据规模下，性能满足要求")
    else:
        print("✗ 部分基准测试未通过")
        print("  请检查算法实现或数据规模")

    print(f"\n图规模: {len(graph.hospitals)} 医院, {len(graph.edges)} 条边")
    print(f"测试路径: {source_id} → {target_id}")

    return all_passed


if __name__ == "__main__":
    success = run_all_benchmarks()
    sys.exit(0 if success else 1)