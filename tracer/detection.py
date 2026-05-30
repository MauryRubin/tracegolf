"""Isolate the white ball: grayscale, brightness threshold, contour filtering."""
import math
import cv2
import numpy as np
from tracer.config import Point, TracerConfig


def to_gray(frame_bgr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)


def threshold_bright(frame_gray: np.ndarray, min_val: int) -> np.ndarray:
    _, mask = cv2.threshold(frame_gray, min_val - 1, 255, cv2.THRESH_BINARY)
    return mask


def circularity(contour) -> float:
    area = cv2.contourArea(contour)
    perimeter = cv2.arcLength(contour, True)
    if perimeter == 0:
        return 0.0
    return float(4.0 * math.pi * area / (perimeter * perimeter))


def find_ball_candidates(mask: np.ndarray, config: TracerConfig):
    """Return centroids of blobs passing area + circularity filters."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates = []
    for c in contours:
        area = cv2.contourArea(c)
        if area < config.min_contour_area or area > config.max_contour_area:
            continue
        if circularity(c) < config.min_circularity:
            continue
        m = cv2.moments(c)
        if m["m00"] == 0:
            continue
        candidates.append(Point(m["m10"] / m["m00"], m["m01"] / m["m00"]))
    return candidates
