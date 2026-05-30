import os
import numpy as np
from tests.conftest import gray_frame, draw_disk
from tracer.video_io import read_video, get_first_frame, write_video, reencode_h264


def test_write_then_read_round_trip(tmp_path):
    frames = [draw_disk(gray_frame(), 30 + i, 50, radius=4) for i in range(10)]
    path = str(tmp_path / "rt.mp4")
    write_video(frames, path, fps=30.0, size=(320, 240))
    read_frames, fps, size = read_video(path)
    assert size == (320, 240)
    assert len(read_frames) == 10
    assert read_frames[0].shape == (240, 320, 3)


def test_get_first_frame_is_rgb(tmp_path):
    frames = [draw_disk(gray_frame(), 30, 50, radius=4) for _ in range(3)]
    path = str(tmp_path / "ff.mp4")
    write_video(frames, path, fps=30.0, size=(320, 240))
    rgb = get_first_frame(path)
    assert rgb.shape == (240, 320, 3)


def test_reencode_h264_produces_playable_file(tmp_path):
    frames = [draw_disk(gray_frame(), 30 + i, 50, radius=4) for i in range(10)]
    src = str(tmp_path / "src.mp4")
    dst = str(tmp_path / "out.mp4")
    write_video(frames, src, fps=30.0, size=(320, 240))
    reencode_h264(src, dst)
    assert os.path.exists(dst) and os.path.getsize(dst) > 0
    # the re-encoded file must be readable back
    read_frames, _, _ = read_video(dst)
    assert len(read_frames) >= 8
