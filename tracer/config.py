"""Immutable value types and tunable parameters for the tracer pipeline."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    x: float
    y: float


@dataclass(frozen=True)
class BBox:
    x: int  # top-left x
    y: int  # top-left y
    w: int
    h: int


@dataclass(frozen=True)
class TracerConfig:
    # Seed ROI used for impact detection (half-width in px around the click).
    roi_size: int = 60
    # Mean abs grayscale diff inside ROI that signals club-ball impact.
    impact_diff_threshold: float = 25.0
    # Predictive "probability cone" for tracking.
    cone_length: float = 450.0
    cone_half_angle_deg: float = 40.0
    # Contour filtering for the ball blob.
    min_contour_area: int = 3
    max_contour_area: int = 500
    min_circularity: float = 0.45
    # Background subtraction (MOG2).
    bg_history: int = 50
    bg_var_threshold: float = 16.0
    # Brightness threshold isolating the white ball.
    brightness_min: int = 200
    # Curve fitting.
    poly_degree: int = 2
    curve_samples: int = 200
    # Rendering (BGR).
    line_color: tuple = (0, 255, 255)
    line_thickness: int = 4
    line_alpha: float = 0.7
