import numpy as np
from tracer.impact import frame_diff_score, find_impact_index


def test_frame_diff_score_zero_for_identical():
    a = np.full((40, 40), 100, dtype=np.uint8)
    assert frame_diff_score(a, a.copy()) == 0.0


def test_frame_diff_score_large_for_big_change():
    a = np.zeros((40, 40), dtype=np.uint8)
    b = np.full((40, 40), 255, dtype=np.uint8)
    assert frame_diff_score(a, b) == 255.0


def test_find_impact_index_returns_first_over_threshold():
    scores = [1.0, 2.0, 1.5, 40.0, 60.0, 5.0]
    assert find_impact_index(scores, threshold=25.0) == 3


def test_find_impact_index_none_when_no_spike():
    scores = [1.0, 2.0, 3.0]
    assert find_impact_index(scores, threshold=25.0) is None
