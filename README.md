# Personal Golf Ball Tracer

Local Streamlit app that overlays a broadcast-style tracer line on a golf swing video.

## Requirements
- Python 3.13
- Tripod-mounted (non-shaky) footage, down-the-line or face-on.

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
streamlit run app.py
```
Then open http://localhost:8501, upload an `.mp4`/`.mov`, click the ball on the
first frame, and press **Generate Tracer**.

## Test
```bash
pytest --cov=tracer --cov-report=term-missing
```

## How it works
Impact detection (ROI frame-diff) → ball tracking (MOG2 background subtraction +
brightness threshold + contour filtering inside a forward "probability cone") →
parabolic curve fit (NumPy) → cumulative alpha-blended trail → H.264 export via
the bundled `imageio-ffmpeg` binary.
