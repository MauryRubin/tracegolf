import cv2
import numpy as np
from tracer.config import TracerConfig
from tracer.detection import to_gray, threshold_bright, circularity, find_ball_candidates


def test_to_gray_shape():
    bgr = np.zeros((20, 30, 3), dtype=np.uint8)
    g = to_gray(bgr)
    assert g.shape == (20, 30)


def test_threshold_bright_keeps_only_bright_pixels():
    g = np.array([[10, 250], [200, 255]], dtype=np.uint8)
    mask = threshold_bright(g, min_val=200)
    assert mask[0, 0] == 0
    assert mask[0, 1] == 255
    assert mask[1, 0] == 255  # 200 >= 200


def test_circularity_circle_near_one():
    mask = np.zeros((100, 100), dtype=np.uint8)
    cv2.circle(mask, (50, 50), 20, 255, -1)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    assert circularity(contours[0]) > 0.85


def test_find_ball_candidates_returns_centroid_of_disk():
    cfg = TracerConfig(min_contour_area=10, max_contour_area=5000, min_circularity=0.5)
    mask = np.zeros((200, 200), dtype=np.uint8)
    cv2.circle(mask, (120, 80), 6, 255, -1)
    cands = find_ball_candidates(mask, cfg)
    assert len(cands) == 1
    assert abs(cands[0].x - 120) <= 2 and abs(cands[0].y - 80) <= 2


def test_find_ball_candidates_rejects_non_circular_blob():
    cfg = TracerConfig(min_contour_area=10, max_contour_area=50000, min_circularity=0.8)
    mask = np.zeros((200, 200), dtype=np.uint8)
    cv2.rectangle(mask, (10, 10), (180, 25), 255, -1)  # long thin bar
    assert find_ball_candidates(mask, cfg) == []
