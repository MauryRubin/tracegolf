"""Impact-frame detection via grayscale frame differencing inside the seed ROI."""
import numpy as np


def frame_diff_score(prev_gray: np.ndarray, curr_gray: np.ndarray) -> float:
    """Mean absolute grayscale difference between two equally-sized ROI crops."""
    diff = np.abs(curr_gray.astype(np.int16) - prev_gray.astype(np.int16))
    return float(diff.mean())


def find_impact_index(scores, threshold: float):
    """Index into `scores` of the first frame whose diff exceeds threshold.

    Returns None if no frame spikes. Note: `scores[i]` compares frame i+1 to i,
    so the caller offsets by +1 to map back to an absolute frame index.
    """
    for i, s in enumerate(scores):
        if s >= threshold:
            return i
    return None
