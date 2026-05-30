"""Personal Golf Ball Tracer — local Streamlit app."""
import os
import tempfile

import cv2
import streamlit as st
from PIL import Image
from streamlit_image_coordinates import streamlit_image_coordinates

from tracer.config import Point, TracerConfig
from tracer.display import display_scale, to_original
from tracer.pipeline import process_video, process_video_manual
from tracer.video_io import read_video

DISPLAY_WIDTH = 520  # px the selection image is shown at (click-friendly size)

st.set_page_config(page_title="Golf Ball Tracer", layout="centered")
st.title("⛳ Personal Golf Ball Tracer")
st.caption("Tripod footage. Scrub to the ball, click it along its flight, generate the tracer.")


def _hex_to_bgr(hex_color: str) -> tuple:
    """Convert a '#rrggbb' hex string to an OpenCV BGR tuple."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (b, g, r)


@st.cache_data(show_spinner="Decoding video…")
def load_frames_rgb(path: str):
    """Decode all frames once (RGB) so scrubbing the slider is near-instant."""
    frames, _, _ = read_video(path)
    return [cv2.cvtColor(f, cv2.COLOR_BGR2RGB) for f in frames]


def build_config_from_sidebar(auto_mode: bool) -> TracerConfig:
    """Line-style sliders always; detection/impact/cone sliders only in auto mode."""
    d = TracerConfig()
    brightness_min, min_circularity = d.brightness_min, d.min_circularity
    min_contour_area, max_contour_area = d.min_contour_area, d.max_contour_area
    impact_diff_threshold, roi_size = d.impact_diff_threshold, d.roi_size
    cone_length, cone_half_angle_deg = d.cone_length, d.cone_half_angle_deg
    with st.sidebar:
        st.header("⚙️ Tuning")
        with st.expander("Line style", expanded=True):
            line_hex = st.color_picker("Line color", "#FFFF00")
            line_thickness = st.slider("Line thickness", 1, 15, d.line_thickness)
            line_alpha = st.slider("Line opacity", 0.1, 1.0, d.line_alpha, 0.05)
        if auto_mode:
            with st.expander("Detection (auto mode)", expanded=False):
                brightness_min = st.slider("Ball brightness threshold", 0, 255, d.brightness_min)
                min_circularity = st.slider("Min circularity", 0.0, 1.0, d.min_circularity, 0.05)
                min_contour_area, max_contour_area = st.slider(
                    "Ball area (px²)", 1, 5000, (d.min_contour_area, d.max_contour_area))
            with st.expander("Impact / cone (auto mode)", expanded=False):
                impact_diff_threshold = st.slider(
                    "Impact sensitivity", 1.0, 100.0, d.impact_diff_threshold, 1.0)
                roi_size = st.slider("Impact ROI half-size (px)", 10, 200, d.roi_size, 5)
                cone_length = st.slider("Cone length (px)", 50.0, 1500.0, d.cone_length, 25.0)
                cone_half_angle_deg = st.slider(
                    "Cone half-angle (°)", 5.0, 90.0, d.cone_half_angle_deg, 1.0)
    return TracerConfig(
        roi_size=roi_size, impact_diff_threshold=impact_diff_threshold,
        cone_length=cone_length, cone_half_angle_deg=cone_half_angle_deg,
        min_contour_area=min_contour_area, max_contour_area=max_contour_area,
        min_circularity=min_circularity, brightness_min=brightness_min,
        line_color=_hex_to_bgr(line_hex), line_thickness=line_thickness,
        line_alpha=line_alpha,
    )


def frame_selector(total: int, key_prefix: str) -> int:
    """Compact scrubber: ◀ / slider / ▶ sharing one session-state frame index."""
    state_key = f"{key_prefix}_frame"
    st.session_state.setdefault(state_key, 0)
    c1, c2, c3 = st.columns([1, 10, 1], vertical_alignment="center")
    if c1.button("◀", key=f"{key_prefix}_prev"):
        st.session_state[state_key] = max(0, st.session_state[state_key] - 1)
    if c3.button("▶", key=f"{key_prefix}_next"):
        st.session_state[state_key] = min(total - 1, st.session_state[state_key] + 1)
    new_idx = c2.slider("Frame", 0, total - 1, st.session_state[state_key],
                        label_visibility="collapsed")
    if new_idx != st.session_state[state_key]:
        st.session_state[state_key] = new_idx
    return st.session_state[state_key]


def select_point(frame_rgb, key: str):
    """Show the frame at DISPLAY_WIDTH; return a click as an original-coords Point or None."""
    orig_w = frame_rgb.shape[1]
    disp = Image.fromarray(frame_rgb)
    disp.thumbnail((DISPLAY_WIDTH, 100000))  # cap width, preserve aspect, never upscale
    coords = streamlit_image_coordinates(disp, key=key)
    if coords is None:
        return None
    scale = display_scale(orig_w, disp.size[0])
    return to_original(Point(float(coords["x"]), float(coords["y"])), scale)


def _show_result(out_path: str):
    st.subheader("Result")
    st.video(out_path)
    with open(out_path, "rb") as fh:
        st.download_button("Download Video", fh, file_name="traced.mp4", mime="video/mp4")


def _run(generate_fn):
    """Run a processing function with a progress bar; show result or error."""
    bar = st.progress(0.0, text="Processing video...")
    try:
        out_path = generate_fn(lambda p: bar.progress(p, text="Processing video..."))
    except Exception as exc:  # surface failures to the user
        bar.empty()
        st.error(f"Processing failed: {exc}")
        st.stop()
    bar.progress(1.0, text="Done!")
    _show_result(out_path)


def manual_flow(in_path, frames_rgb, total, config):
    st.subheader("1. Scrub to the ball, click it — repeat along the flight")
    st.caption("Add points at: impact, mid-flight, the peak, and where it lands. "
               "The earliest point you add is where the trace starts.")
    idx = frame_selector(total, "manual")
    clicked = select_point(frames_rgb[idx], key=f"manual_click_{idx}")

    anchors = st.session_state.setdefault("anchors", [])
    if clicked is not None:
        signature = (idx, round(clicked.x, 1), round(clicked.y, 1))
        if st.session_state.get("last_click") != signature:  # ignore repeat reruns
            anchors.append((idx, clicked))
            st.session_state["anchors"] = anchors
            st.session_state["last_click"] = signature
            st.rerun()

    if anchors:
        st.write("**Anchor points** (frame → x, y):")
        for f, p in sorted(anchors):
            st.write(f"- Frame {f} → ({p.x:.0f}, {p.y:.0f})")
        u1, u2 = st.columns(2)
        if u1.button("Undo last point"):
            anchors.pop()
            st.session_state["anchors"] = anchors
            st.session_state.pop("last_click", None)
            st.rerun()
        if u2.button("Clear all points"):
            st.session_state["anchors"] = []
            st.session_state.pop("last_click", None)
            st.rerun()

    distinct = len({f for f, _ in anchors})
    st.subheader("2. Generate the tracer")
    if distinct < 2:
        st.info("Add at least 2 points on different frames (3–4 gives a smoother arc).")
    elif st.button("Generate Tracer", type="primary"):
        _run(lambda cb: process_video_manual(in_path, anchors, config, progress_cb=cb))


def auto_flow(in_path, frames_rgb, total, config):
    st.subheader("1. Scrub to impact, then click the ball")
    auto_impact = st.checkbox("Auto-detect impact frame", value=False)
    idx = 0 if auto_impact else frame_selector(total, "auto")
    clicked = select_point(frames_rgb[idx], key=f"auto_click_{idx}")
    if clicked is not None:
        st.session_state["seed"] = clicked
        st.session_state["impact_frame"] = idx
        st.success(f"Ball at ({clicked.x:.0f}, {clicked.y:.0f}); impact frame {idx}.")

    if st.session_state.get("seed") is not None:
        st.subheader("2. Generate the tracer")
        if st.button("Generate Tracer", type="primary"):
            impact_arg = None if auto_impact else st.session_state.get("impact_frame")
            _run(lambda cb: process_video(
                in_path, st.session_state["seed"], config,
                impact_index=impact_arg, progress_cb=cb))


mode = st.radio("Tracing mode", ["Manual arc (recommended)", "Auto-detect"], horizontal=True)
auto_mode = mode.startswith("Auto")
config = build_config_from_sidebar(auto_mode)

uploaded = st.file_uploader("Upload swing video", type=["mp4", "mov"])
if uploaded is not None:
    work_dir = st.session_state.setdefault("work_dir", tempfile.mkdtemp())
    in_path = os.path.join(work_dir, uploaded.name)
    if st.session_state.get("in_path") != in_path:
        with open(in_path, "wb") as fh:
            fh.write(uploaded.getbuffer())
        st.session_state["in_path"] = in_path
        st.session_state["anchors"] = []
        st.session_state.pop("last_click", None)
        load_frames_rgb.clear()

    try:
        frames_rgb = load_frames_rgb(in_path)
    except ValueError as exc:
        st.error(f"Could not read the video: {exc}")
        st.stop()
    total = len(frames_rgb)

    if auto_mode:
        auto_flow(in_path, frames_rgb, total, config)
    else:
        manual_flow(in_path, frames_rgb, total, config)
