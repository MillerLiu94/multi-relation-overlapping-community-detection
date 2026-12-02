"""Generate seeded general blood-related pairs independently of other facts."""
from .pairings import degree_bounded_pairs, validate_pair_bounds


def validate_blood_bounds(people_count, bounds):
    validate_pair_bounds(people_count, bounds, "血緣")


def blood_edges(people, bounds, seed):
    """Build undirected blood pairs from their own deterministic random stream."""
    return degree_bounded_pairs(people, bounds, seed, "blood-v1", "血緣")
