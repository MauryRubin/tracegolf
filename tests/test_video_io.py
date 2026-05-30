import os
import numpy as np
import pytest
from tests.conftest import gray_frame, draw_disk
from tracer.video_io import (
    read_video,
    get_first_frame,
    get_frame,
    frame_count,
    write_video,
    reencode_h264,
)


def _brightest_column(rgb) -> int:
    """Column index with the most brightness — locates a bright disk's x."""
    gray = rgb.mean(axis=2)
    return int(gray.sum(axis=0).argmax())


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


def test_frame_count_matches_written(tmp_path):
    frames = [draw_disk(gray_frame(), 30, 50, radius=4) for _ in range(7)]
    path = str(tmp_path / "fc.mp4")
    write_video(frames, path, fps=30.0, size=(320, 240))
    assert frame_count(path) == 7


def test_get_frame_returns_requested_frame(tmp_path):
    # A bright disk that slides right as the frame index grows.
    frames = [draw_disk(gray_frame(), 40 + i * 25, 120, radius=10) for i in range(8)]
    path = str(tmp_path / "gf.mp4")
    write_video(frames, path, fps=30.0, size=(320, 240))

    early = get_frame(path, 1)
    late = get_frame(path, 6)
    assert early.shape == (240, 320, 3)
    # The disk has moved right, so the brightest column shifts right too.
    assert _brightest_column(late) > _brightest_column(early)
    # Frame 0 via get_frame equals the dedicated first-frame helper.
    assert np.array_equal(get_frame(path, 0), get_first_frame(path))


def test_get_frame_out_of_range_raises(tmp_path):
    frames = [draw_disk(gray_frame(), 30, 50, radius=4) for _ in range(3)]
    path = str(tmp_path / "oor.mp4")
    write_video(frames, path, fps=30.0, size=(320, 240))
    with pytest.raises(ValueError):
        get_frame(path, 99)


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
