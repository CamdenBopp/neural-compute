"""Independent numerical sets and entirely untrained expression structures."""

import itertools

import numpy as np

from phase2.core import oracle_values, predict


def error_metrics(reference, actual):
    reference, actual = np.asarray(reference, dtype=np.float64), np.asarray(actual, dtype=np.float64)
    finite = np.isfinite(reference) & np.isfinite(actual)
    if np.all(finite):
        residual = actual - reference
        return {'rmse': float(np.sqrt(np.mean(residual ** 2))),
                'max_absolute_error': float(np.max(np.abs(residual))), 'finite_fraction': 1.0}
    return {'rmse': None, 'max_absolute_error': None, 'finite_fraction': float(np.mean(finite)),
            'nonfinite_values': int(np.sum(~finite))}


def numerical_sets(seed=1701):
    rng = np.random.default_rng(seed)
    axis = np.linspace(-1, 1, 65)
    a, b = np.meshgrid(axis, axis)
    in_range = np.stack([a.ravel(), b.ravel()], axis=-1).astype(np.float32)
    random = rng.uniform(-1, 1, (8192, 2)).astype(np.float32)
    out_range = (rng.uniform(1, 2, (8192, 2)) * rng.choice([-1, 1], (8192, 2))).astype(np.float32)
    return {'interpolation_grid': in_range, 'interpolation_random': random, 'range_extrapolation': out_range}


def evaluate_numerical(model, datasets):
    result = {}
    for name, coordinates in datasets.items():
        references = oracle_values(coordinates)
        operations = np.repeat(np.arange(4, dtype=np.int32), len(coordinates))
        query = np.tile(coordinates, (4, 1))
        actual = predict(model, query, operations).reshape(4, len(coordinates))
        result[name] = {str(operation): error_metrics(references[:, operation], actual[operation]) for operation in range(4)}
    return result


def graph_suite(seed=1701):
    rng = np.random.default_rng(seed)
    graphs = []
    for operations in itertools.product(range(4), repeat=2):
        graph = [(op, 0 if i == 0 else i + 1, 1) for i, op in enumerate(operations)]
        graphs.append({'family': 'all_two_operation_combinations', 'nodes': graph})
    for length, count in [(4, 24), (8, 24), (16, 16), (32, 16)]:
        for _ in range(count):
            graph = [(int(rng.integers(4)), 0 if i == 0 else i + 1, 1) for i in range(length)]
            graphs.append({'family': f'chain_length_{length}', 'nodes': graph})
    for depth in [2, 3, 4]:
        for _ in range(16):
            graph = []

            def tree(level):
                if level == 0:
                    return int(rng.integers(2))
                left, right = tree(level - 1), tree(level - 1)
                operation = int(rng.integers(2 if level == depth else 4))
                graph.append((operation, left, right))
                return len(graph) + 1

            tree(depth)
            graphs.append({'family': f'balanced_tree_depth_{depth}', 'nodes': graph})
    for _ in range(16):
        graph = []
        for node in range(8):
            left = 0 if node == 0 else node + 1
            right = int(rng.integers(node + 2))
            graph.append((int(rng.integers(4)), left, right))
        graphs.append({'family': 'shared_dependency_dag_8', 'nodes': graph})
    return graphs


def execute_graph(model, graph, coordinates):
    registers = [coordinates[:, 0], coordinates[:, 1]]
    for operation, left, right in graph:
        features = np.stack([registers[left], registers[right]], axis=-1)
        if not np.all(np.isfinite(features)):
            return np.full(len(coordinates), np.nan, dtype=np.float32)
        registers.append(predict(model, features, np.full(len(coordinates), operation, dtype=np.int32)))
    return registers[-1]


def graph_reference(graph, coordinates):
    registers = [coordinates[:, 0].astype(np.float64), coordinates[:, 1].astype(np.float64)]
    for operation, left, right in graph:
        features = np.stack([registers[left], registers[right]], axis=-1)
        registers.append(oracle_values(features)[:, operation])
    return registers[-1]


def evaluate_graphs(model, graphs, coordinates):
    cases = []
    for graph in graphs:
        expected = graph_reference(graph['nodes'], coordinates)
        actual = execute_graph(model, graph['nodes'], coordinates)
        cases.append({'family': graph['family'], 'nodes': graph['nodes'], **error_metrics(expected, actual)})
    summary = {}
    for family in sorted({case['family'] for case in cases}):
        group = [c for c in cases if c['family'] == family]
        finite = [c for c in group if c['rmse'] is not None]
        summary[family] = {'graphs': len(group), 'nonfinite_graphs': len(group) - len(finite),
                           'mean_rmse_over_finite_graphs': float(np.mean([c['rmse'] for c in finite])) if finite else None,
                           'worst_rmse': max(c['rmse'] for c in finite) if finite else None,
                           'worst_absolute_error': max(c['max_absolute_error'] for c in finite) if finite else None}
    return {'summary': summary, 'cases': cases}
