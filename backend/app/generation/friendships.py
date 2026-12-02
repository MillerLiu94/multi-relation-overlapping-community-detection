"""Construct seeded, independent undirected friendship pairs with degree bounds."""
from .pairings import degree_bounded_pairs, validate_pair_bounds


def validate_friend_bounds(people_count, bounds):
    validate_pair_bounds(people_count, bounds, "好友")


def friendship_edges(people, bounds, seed):
    """Build friendship edges using a stream independent of other relations."""
    return degree_bounded_pairs(people, bounds, seed, "friendships-v1", "好友")
