import numpy as np
import pytest

from app.analytics.binary_search import lower_bound, upper_bound
from app.analytics.bootstrap import mean_profit_ci
from app.analytics.hash_map import top_by_profit
from app.analytics.minhash_lsh import MinHashLSH
from app.analytics.segment_tree import SegmentTree


def test_binary_search_bounds():
    values = [1, 3, 3, 5, 8]

    assert (lower_bound(values, 3), upper_bound(values, 3)) == (1, 3)
    assert (lower_bound(values, 0), upper_bound(values, 0)) == (0, 0)
    assert (lower_bound(values, 10), upper_bound(values, 10)) == (5, 5)
    assert (lower_bound([], 1), upper_bound([], 1)) == (0, 0)


def test_hash_map_aggregation():
    result = top_by_profit(["France", "Germany", "France"], [100.0, 50.0, 150.0], limit=2)

    assert result == [
        {"name": "France", "profit": 250.0, "orders": 2},
        {"name": "Germany", "profit": 50.0, "orders": 1},
    ]


def test_segment_tree_query_and_update():
    tree = SegmentTree([5.0, -2.0, 7.0, 3.0])

    assert tree.query(0, 4) == (13.0, -2.0, 7.0)
    assert tree.query(1, 3) == (5.0, -2.0, 7.0)

    tree.update(1, 10.0)
    assert tree.query(0, 4) == (25.0, 3.0, 10.0)
    assert tree.query(1, 3) == (17.0, 7.0, 10.0)


def test_bootstrap_confidence_interval():
    result = mean_profit_ci(np.array([10.0, 20.0, 30.0, 40.0]), n_resamples=200)

    assert result["ci_low"] <= result["mean"] <= result["ci_high"]
    assert result["resamples"] == 200


def test_minhash_lsh_finds_similar_sets():
    model = MinHashLSH(num_hashes=64, threshold=0.2)
    signatures = {
        "A": model.signature({"x", "y", "z"}),
        "B": model.signature({"x", "y", "z", "w"}),
        "C": model.signature({"p", "q", "r"}),
    }
    model.fit(signatures)

    candidates = model.candidates(signatures, "A")

    assert "B" in candidates
    assert "C" not in candidates
    assert "A" not in candidates
