"""Personal Golf Ball Tracer — local Streamlit app."""
import os
import tempfile

import streamlit as st
from PIL import Image
from streamlit_image_coordinates import streamlit_image_coordinates

from tracer.config import Point, TracerConfig
from tracer.pipeline import process_video
from tracer.video_io import get_first_frame

st.set_page_config(page_title="Golf Ball Tracer", layout="centered")
st.title("⛳ Personal Golf Ball Tracer")
st.caption("Tripod footage only. Upload a swing, click the ball, generate the tracer.")


def _hex_to_bgr(hex_color: str) -> tuple:
    """Convert a '#rrggbb' hex string to an OpenCV BGR tuple."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (b, g, r)


def build_config_from_sidebar() -> TracerConfig:
    """Render tuning sliders and return a fresh TracerConfig from their values.

    Defaults match TracerConfig so the sidebar reflects the baseline tuning.
    """
    d = TracerConfig()  # baseline defaults for slider starting points
    with st.sidebar:
        st.header("⚙️ Tuning")
        st.caption("Adjust if the trace misses the ball on real footage.")

        with st.expander("Detection", expanded=True):
            brightness_min = st.slider(
                "Ball brightness threshold", 0, 255, d.brightness_min,
                help="Lower if the ball isn't bright white; higher to reject glare.",
            )
            min_circularity = st.slider(
                "Min circularity", 0.0, 1.0, d.min_circularity, 0.05,
                help="How round a blob must be to count as the ball.",
            )
            min_contour_area, max_contour_area = st.slider(
                "Ball area (px²)", 1, 3000, (d.min_contour_area, d.max_contour_area),
                help="Filter blobs by size to ignore the clubhead and body.",
            )

        with st.expander("Impact", expanded=False):
            impact_diff_threshold = st.slider(
                "Impact sensitivity", 1.0, 100.0, d.impact_diff_threshold, 1.0,
                help="Lower triggers impact on smaller motion; raise to avoid false starts.",
            )
            roi_size = st.slider(
                "Impact ROI half-size (px)", 10, 200, d.roi_size, 5,
                help="Box around the ball watched for the club strike.",
            )

        with st.expander("Tracking cone", expanded=False):
            cone_length = st.slider(
                "Cone length (px)", 50.0, 1500.0, d.cone_length, 25.0,
                help="How far ahead to search for the ball each frame.",
            )
            cone_half_angle_deg = st.slider(
                "Cone half-angle (°)", 5.0, 90.0, d.cone_half_angle_deg, 1.0,
                help="Widen if the ball curves sharply; narrow to reject noise.",
            )

        with st.expander("Line style", expanded=False):
            line_hex = st.color_picker("Line color", "#FFFF00")
            line_thickness = st.slider("Line thickness", 1, 15, d.line_thickness)
            line_alpha = st.slider("Line opacity", 0.1, 1.0, d.line_alpha, 0.05)

    return TracerConfig(
        roi_size=roi_size,
        impact_diff_threshold=impact_diff_threshold,
        cone_length=cone_length,
        cone_half_angle_deg=cone_half_angle_deg,
        min_contour_area=min_contour_area,
        max_contour_area=max_contour_area,
        min_circularity=min_circularity,
        brightness_min=brightness_min,
        line_color=_hex_to_bgr(line_hex),
        line_thickness=line_thickness,
        line_alpha=line_alpha,
    )


config = build_config_from_sidebar()

uploaded = st.file_uploader("Upload swing video", type=["mp4", "mov"])

if uploaded is not None:
    work_dir = st.session_state.setdefault("work_dir", tempfile.mkdtemp())
    in_path = os.path.join(work_dir, uploaded.name)
    with open(in_path, "wb") as fh:
        fh.write(uploaded.getbuffer())
    st.session_state["in_path"] = in_path

    try:
        first_rgb = get_first_frame(in_path)
    except ValueError as exc:
        st.error(f"Could not read the video: {exc}")
        st.stop()

    st.subheader("1. Click precisely on the ball")
    coords = streamlit_image_coordinates(Image.fromarray(first_rgb), key="ball_click")
    if coords is not None:
        st.session_state["seed"] = Point(float(coords["x"]), float(coords["y"]))
        st.success(f"Ball position recorded at ({coords['x']}, {coords['y']}).")

    if st.session_state.get("seed") is not None:
        st.subheader("2. Generate the tracer")
        if st.button("Generate Tracer", type="primary"):
            bar = st.progress(0.0, text="Processing video...")
            try:
                out_path = process_video(
                    st.session_state["in_path"],
                    st.session_state["seed"],
                    config,
                    progress_cb=lambda p: bar.progress(p, text="Processing video..."),
                )
            except Exception as exc:  # surface failures to the user
                bar.empty()
                st.error(f"Processing failed: {exc}")
                st.stop()
            bar.progress(1.0, text="Done!")

            st.subheader("3. Result")
            st.video(out_path)
            with open(out_path, "rb") as fh:
                st.download_button(
                    "Download Video", fh, file_name="traced.mp4", mime="video/mp4"
                )
