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
                    TracerConfig(),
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
