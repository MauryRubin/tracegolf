from tests.conftest import draw_disk, gray_frame
from tracer.config import Point, TracerConfig
from tracer.tracking import select_best_candidate, track_ball


def test_select_best_candidate_none_when_empty():
    assert select_best_candidate([], Point(10, 10), None, TracerConfig()) is None


def test_select_best_candidate_picks_nearest_in_cone():
    cfg = TracerConfig()
    last = Point(100, 100)
    prev = Point(90, 100)  # moving +x
    cands = [Point(120, 98), Point(70, 100)]  # second is behind -> out of cone
    chosen = select_best_candidate(cands, last, prev, cfg)
    assert chosen == Point(120, 98)


def test_select_best_candidate_radius_mode_after_impact():
    cfg = TracerConfig()
    # prev is None -> direction zero -> radius mode, nearest wins
    chosen = select_best_candidate([Point(105, 95), Point(300, 300)], Point(100, 100), None, cfg)
    assert chosen == Point(105, 95)


def test_track_ball_follows_moving_disk():
    cfg = TracerConfig()
    frames = []
    for i in range(12):
        if i < 3:
            frames.append(draw_disk(gray_frame(), 60, 200, radius=4))
        else:
            frames.append(draw_disk(gray_frame(), 60 + 8 * i, 200 - 6 * i, radius=4))
    detections = track_ball(frames, impact_index=3, seed=Point(60, 200), config=cfg)
    # seed + several tracked frames
    assert len(detections) >= 5
    # x should generally increase over the flight
    xs = [p.x for _, p in detections]
    assert xs[-1] > xs[0]
