"""Build seeded simple undirected graphs with bounded person degrees."""
import random


def validate_pair_bounds(people_count, bounds, label):
    from .config import ConfigurationError

    low, high = bounds.minimum, bounds.maximum
    if (not isinstance(low, int) or not isinstance(high, int) or
            low < 0 or high < low):
        raise ConfigurationError(f"{label}數須為非負整數，且最小值不得大於最大值。")
    if not people_count:
        return
    if low > people_count - 1:
        raise ConfigurationError(
            f"{label}數最小值 {low} 超過每人可配對的 {people_count - 1} 人，無法滿足。")
    if people_count % 2 and low == high and low % 2:
        raise ConfigurationError(
            f"人物數與固定{label}數皆為奇數，{label}總數必須為偶數，因此無法滿足。")


def degree_bounded_pairs(people, bounds, seed, stream, label):
    """Construct a valid low-degree graph, then fill random remaining pairs."""
    n = len(people)
    validate_pair_bounds(n, bounds, label)
    if n < 2 or bounds.maximum == 0:
        return set()
    rng = random.Random(f"{stream}:{seed}")
    order = list(people)
    rng.shuffle(order)
    cap = min(bounds.maximum, n - 1)
    degree = bounds.minimum
    near_regular = n % 2 == 1 and degree % 2 == 1
    construction_degree = degree + int(near_regular)
    edges, degrees = set(), [0] * n

    def pair(a, b):
        return (a, b) if a < b else (b, a)

    def add(a, b):
        edge = pair(a, b)
        if edge not in edges:
            edges.add(edge)
            degrees[a] += 1
            degrees[b] += 1

    for offset in range(1, construction_degree // 2 + 1):
        for index in range(n):
            add(index, (index + offset) % n)
    if construction_degree % 2:
        for index in range(n // 2):
            add(index, index + n // 2)
    if near_regular:
        for index in range(0, n - 1, 2):
            edges.remove(pair(index, index + 1))
            degrees[index] -= 1
            degrees[index + 1] -= 1

    vertices = list(range(n))
    rng.shuffle(vertices)
    for source in vertices:
        if degrees[source] >= cap:
            continue
        start = rng.randrange(n)
        for step in range(n):
            target = vertices[(start + step) % n]
            if source != target and degrees[target] < cap:
                add(source, target)
            if degrees[source] >= cap:
                break
    return {(order[a], order[b]) for a, b in edges}
