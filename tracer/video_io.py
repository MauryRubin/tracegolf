"""Reading frames, grabbing the first frame, writing, and H.264 re-encoding."""
import subprocess
import cv2
import imageio_ffmpeg


def read_video(path: str):
    """Return (frames[list[BGR ndarray]], fps, (w, h))."""
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError(f"could not open video: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    cap.release()
    if not frames:
        raise ValueError(f"no frames decoded from: {path}")
    h, w = frames[0].shape[:2]
    return frames, float(fps), (w, h)


def frame_count(path: str) -> int:
    """Return the number of frames in the video (>= 1), without decoding them all."""
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError(f"could not open video: {path}")
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return max(1, count)


def get_frame(path: str, index: int):
    """Return frame `index` as an RGB ndarray for display/click selection."""
    if index < 0:
        raise ValueError(f"frame index must be >= 0, got {index}")
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError(f"could not open video: {path}")
    if index > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, index)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise ValueError(f"could not read frame {index} from: {path}")
    return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)


def get_first_frame(path: str):
    """Return the first frame as an RGB ndarray for display/click selection."""
    return get_frame(path, 0)


def write_video(frames, path: str, fps: float, size) -> str:
    """Write BGR frames with the mp4v codec (intermediate, not browser-ideal)."""
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path, fourcc, fps, size)
    if not writer.isOpened():
        raise ValueError(f"could not open VideoWriter for: {path}")
    for frame in frames:
        writer.write(frame)
    writer.release()
    return path


def reencode_h264(src: str, dst: str) -> str:
    """Re-encode to H.264/yuv420p so browsers + Streamlit can play it inline."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [ffmpeg, "-y", "-i", src, "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", dst],
        check=True, capture_output=True,
    )
    return dst
