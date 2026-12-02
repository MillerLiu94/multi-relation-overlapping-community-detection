"""Enumerate all maximal cliques in an undirected graph."""
from collections import Counter
from itertools import combinations
from math import isfinite


def maximal_cliques(neighbors: dict[str, set[str]], minimum_size: int) -> list[list[str]]:
    # Bron–Kerbosch with pivoting. The explicit stack avoids Python's recursion limit.
    stack: list[tuple[tuple[str, ...], set[str], set[str]]] = [((), set(neighbors), set())]
    communities = []
    while stack:
        clique, candidates, excluded = stack.pop()
        if len(clique) + len(candidates) < minimum_size:
            continue
        if not candidates and not excluded:
            communities.append(sorted(clique))
            continue

        pivot = max(candidates | excluded, key=lambda person: len(candidates & neighbors[person]))
        for person in candidates - neighbors[pivot]:
            adjacent = neighbors[person]
            stack.append(((*clique, person), candidates & adjacent, excluded & adjacent))
            candidates.remove(person)
            excluded.add(person)

    return sorted(communities)


def threshold_neighbors(people, positions, matrix, threshold):
    neighbors = {person: set() for person in people}
    for first, second in combinations(people, 2):
        distance = matrix[positions[first]][positions[second]]
        if isinstance(distance, (int, float)) and isfinite(distance) and distance <= threshold:
            neighbors[first].add(second)
            neighbors[second].add(first)
    return neighbors


def cluster_distances(people, matrix, threshold, minimum_size, missing):
    if missing:
        return None, None, None
    positions = {person: index for index, person in enumerate(people)}
    neighbors = threshold_neighbors(people, positions, matrix, threshold)
    communities = maximal_cliques(neighbors, minimum_size)
    edge_count = sum(map(len, neighbors.values())) // 2
    return edge_count, communities, overlapping_members(communities)


def overlapping_members(communities):
    memberships = Counter(person for group in communities for person in set(group))
    return sorted(person for person, count in memberships.items() if count > 1)
