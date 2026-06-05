# Implementation Plan: iPhone-style client-side video scrubber for tracegolf

## Context
The user wants the video timeline scrubbing to feel "like scrubbing on an iPhone" — smooth, live, frame-by-frame as you drag. Currently, Streamlit's native `st.slider` only reruns on mouse RELEASE, making scrubbing a laggy server round-trip per frame. To achieve true iPhone-like scrubbing, the frame-swapping must happen **client-side in the browser** with no server round-trip during drag.

## Proposed Solution
Build a small **custom Streamlit component** (no-build declared component with vanilla JS) that replaces `frame_selector` + `select_point`, enabling:
- Pre-encoded base64 JPEG frames (cached, ~520px wide)
- Live client-side image swap during drag (zero lag)
- Click detection with coordinate mapping to original frame coords
- Keyboard stepping (arrow keys for ±1 frame)
- Proper state persistence across reruns via nonce-dedup

## Technical Validation

### Declared Component Approach
The no-build `declare_component(name, path=...)` approach is sound and proven:
- `streamlit-image-coordinates` (existing dependency) uses this exact pattern
- Bidirectional `setComponentValue` works only with declared components
- Vanilla JS + postMessage protocol = zero npm/build dependencies

### postMessage Protocol (vanilla JS, no npm)
The protocol works as follows:

**Inbound (Streamlit → iframe):**
- `message.type === "streamlit:render"` → args at `event.data.args`, theme at `event.data.theme`

**Outbound (iframe → Streamlit):**
- Post `componentReady` after listener attached (tells host to send first RENDER)
- Post `setFrameHeight` after image loads and on resize (via ResizeObserver)
- Post `setComponentValue({frame, x, y, nonce})` on click (triggers rerun)

**Critical ordering:** attach listener BEFORE posting `componentReady`, or miss the first RENDER.

### State Persistence & Nonce
- Component takes `start_frame` arg (read from `session_state[f"{key}_frame"]`, default 0)
- Click payload includes current `frame` — Python persists it to `session_state` BEFORE rerun
- **Nonce dedup:** each click has `nonce = Date.now()`. Python stores `last_nonce` in `session_state`. Only treat as NEW click if `nonce != last_nonce`. This prevents duplicate anchor appends on rerun.
- Scrubbing alone never calls `setComponentValue` (stays client-side). Only clicks round-trip.

### Performance & Payload
- **Base64 size:** 150–300 frames at 520px ≈ 4–10 MB base64 text (JPEG quality ~75). Acceptable for local app.
- **Instant image swaps:** Pre-create `Image` objects on RENDER, then swap visible `img.src` on slider `input`. Browser cache = instant swap (no re-decode).
- **Memory:** Full preload ~90 MB for 150 frames. For >250 frames, use sliding-window preload (current frame ±30) to bound memory.
- **Re-render guard:** Track payload version in JS. Only rebuild image set when `frames` identity changes. Prevents stutter on unrelated reruns.

## File Structure

```
tracer/
  scrubber/
    __init__.py           # declare_component + scrub_select() wrapper
    frontend/
      index.html          # vanilla JS+HTML+CSS (no build, no assets)
  frames.py               # Pure encoder: RGB numpy → base64 JPEG (cacheable)
  display.py              # (existing, reused for coord mapping)
```

**Why this structure:**
- `tracer/scrubber/` mirrors `streamlit_image_coordinates` ecosystem convention
- `tracer/frames.py` (not in scrubber package) keeps encoding pure + testable without Streamlit
- `frontend/index.html` self-contained (inline `<style>` + `<script>`) = zero build

## Implementation Steps

### 1. Pure Encoding Helpers (`tracer/frames.py`)
```python
def encode_frame_b64(frame_rgb, width=520, quality=75) -> str
def encode_frames_b64(frames_rgb, width=520, quality=75) -> list[str]
```
- Uses PIL: `Image.fromarray(...).thumbnail((width, big))`, save to BytesIO as JPEG, base64-encode
- Prefix: `data:image/jpeg;base64,...`
- Pure function, no Streamlit import → unit-testable

### 2. Unit Tests (`tests/test_frames.py`)
- Encoding returns correct data URI prefix
- Downscale: output width ≤ 520px
- Aspect ratio preserved
- Never upscales (300px input stays 300px)
- Round-trip: decode base64 → PIL → verify width
- `encode_frames_b64` returns list of correct length

### 3. Click Mapping (`tracer/scrubber/_map.py` or inline)
```python
def map_click(coords: dict, orig_w: int, shown_w: int) -> Point
```
- Pure function: `display_scale(orig_w, shown_w)` + `to_original(Point(coords['x'], coords['y']), scale)`
- Unit-testable

### 4. Frontend Component (`tracer/scrubber/frontend/index.html`)
Key features:
- **Handshake:**
  - Attach `message` listener on `DOMContentLoaded`
  - Post `componentReady` to tell Streamlit to send RENDER
  - On `render` event: read args (`frames`, `start_frame`, `width`, `show_slider`, `key`)
  
- **Image management:**
  - Guard payload changes with version tracking (avoid re-decode on every rerun)
  - Pre-create `Image` objects: `imgs = frames.map(src => { const im = new Image(); im.src = src; return im; })`
  - Show first image on load
  
- **Slider (range input):**
  - On `input` event: set visible `img.src = frames[slider.value]` (instant, no setComponentValue)
  - Optional `display: none` if `show_slider === false` (for auto-impact mode)
  
- **Keyboard:**
  - `ArrowLeft`/`ArrowRight` on document: update slider value ±1, swap image (client-side)
  
- **Click detection:**
  - `img.onclick`: compute `(x, y)` in display pixels (account for img offset + scale)
  - Post `setComponentValue({frame: slider.value, x, y, nonce: Date.now()})`
  
- **Frame height:**
  - Post `setFrameHeight` on `img.onload`, after layout, on `window.resize`
  - Use ResizeObserver for robust detection
  
- **Theme (optional):** Use `event.data.theme.backgroundColor` for slider track color (non-critical)

### 5. Python Wrapper (`tracer/scrubber/__init__.py`)
```python
from pathlib import Path
import streamlit as st
from streamlit.components.v1 import declare_component
from tracer.display import display_scale, to_original

_component = declare_component(
    "tracegolf_scrubber",
    path=str(Path(__file__).parent / "frontend")
)

def scrub_select(frames_b64: list[str], total: int, orig_w: int, shown_w: int, 
                 key: str, start_frame: int = 0) -> tuple[int, Point | None]:
    """
    Interactive scrubber + click selector.
    Returns (frame_index, Point_in_original_coords_or_None).
    """
    last_nonce_key = f"{key}_last_nonce"
    frame_key = f"{key}_frame"
    
    st.session_state.setdefault(frame_key, start_frame)
    st.session_state.setdefault(last_nonce_key, None)
    
    value = _component(
        frames=frames_b64,
        start_frame=st.session_state[frame_key],
        width=shown_w,
        show_slider=True,
        key=key
    )
    
    if value is None:
        return st.session_state[frame_key], None
    
    # Check if new click (nonce guard)
    nonce = value.get("nonce")
    if nonce == st.session_state[last_nonce_key]:
        return st.session_state[frame_key], None  # Rerun of same value, skip
    
    # Update frame and nonce
    frame = value["frame"]
    st.session_state[frame_key] = frame
    st.session_state[last_nonce_key] = nonce
    
    # Map click to original coords
    if value.get("x") is not None and value.get("y") is not None:
        point = map_click({"x": value["x"], "y": value["y"]}, orig_w, shown_w)
        return frame, point
    
    return frame, None
```

### 6. Update `app.py`
- Remove `frame_selector` function (lines 72–82)
- Remove `select_point` function (lines 85–94)
- Add import: `from tracer.scrubber import scrub_select`
- Add import: `from tracer.frames import encode_frames_b64`

**New cache next to `load_frames_rgb`:**
```python
@st.cache_data(show_spinner="Preparing scrubber…")
def load_frames_b64(path: str):
    """Encode frames to base64 for client-side scrubbing (separate from numpy cache)."""
    return encode_frames_b64(load_frames_rgb(path), width=DISPLAY_WIDTH)
```

**`manual_flow` (lines 117–154):**
```python
def manual_flow(in_path, frames_rgb, total, config):
    st.subheader("1. Scrub to the ball, click it — repeat along the flight")
    st.caption("Add points at: impact, mid-flight, the peak, and where it lands. "
               "The earliest point you add is where the trace starts.")
    
    frames_b64 = load_frames_b64(in_path)
    orig_w = frames_rgb[0].shape[1]
    idx, clicked = scrub_select(frames_b64, total, orig_w, DISPLAY_WIDTH, key="manual")
    
    anchors = st.session_state.setdefault("anchors", [])
    if clicked is not None:
        anchors.append((idx, clicked))
        st.session_state["anchors"] = anchors
        st.rerun()
    
    if anchors:
        st.write("**Anchor points** (frame → x, y):")
        for f, p in sorted(anchors):
            st.write(f"- Frame {f} → ({p.x:.0f}, {p.y:.0f})")
        u1, u2 = st.columns(2)
        if u1.button("Undo last point"):
            anchors.pop()
            st.session_state["anchors"] = anchors
            st.rerun()
        if u2.button("Clear all points"):
            st.session_state["anchors"] = []
            st.rerun()
    
    distinct = len({f for f, _ in anchors})
    st.subheader("2. Generate the tracer")
    if distinct < 2:
        st.info("Add at least 2 points on different frames (3–4 gives a smoother arc).")
    elif st.button("Generate Tracer", type="primary"):
        _run(lambda cb: process_video_manual(in_path, anchors, config, progress_cb=cb))
```

**`auto_flow` (lines 156–172):**
```python
def auto_flow(in_path, frames_rgb, total, config):
    st.subheader("1. Scrub to impact, then click the ball")
    auto_impact = st.checkbox("Auto-detect impact frame", value=False)
    
    if auto_impact:
        # Show frame 0 with hidden slider (click only)
        frames_b64 = load_frames_b64(in_path)
        orig_w = frames_rgb[0].shape[1]
        idx, clicked = scrub_select(frames_b64, total, orig_w, DISPLAY_WIDTH, key="auto", show_slider=False)
    else:
        frames_b64 = load_frames_b64(in_path)
        orig_w = frames_rgb[0].shape[1]
        idx, clicked = scrub_select(frames_b64, total, orig_w, DISPLAY_WIDTH, key="auto")
    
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
```

**Cleanup on new upload (lines 183–189):**
```python
if st.session_state.get("in_path") != in_path:
    with open(in_path, "wb") as fh:
        fh.write(uploaded.getbuffer())
    st.session_state["in_path"] = in_path
    st.session_state["anchors"] = []
    load_frames_rgb.clear()
    load_frames_b64.clear()  # Add this
```

**Remove from `requirements.txt`:**
- `streamlit-image-coordinates>=0.1.9` (after verification complete)

### 7. Testing

**Unit tests (all pytest):**
- `tests/test_frames.py`: encoding, downscaling, aspect, no upscale, round-trip
- `tests/test_scrubber_map.py` (or add to `test_display.py`): click → original coords mapping
- All existing tests stay green

**Manual/E2E smoke tests (Playwright, optional but recommended):**
- Drag slider → image swaps, NO websocket traffic during drag
- Click image → anchor appears once (nonce dedup)
- Same-pixel double-click → two anchors (nonce increments)
- Add anchor → `st.rerun()` → slider stays at same frame
- Keyboard arrow keys → frame increments, image swaps, no rerun

## Critical Files to Create/Modify
1. `/Users/sydneymalek/Desktop/Coding/tracegolf/tracer/frames.py` (new)
2. `/Users/sydneymalek/Desktop/Coding/tracegolf/tracer/scrubber/__init__.py` (new)
3. `/Users/sydneymalek/Desktop/Coding/tracegolf/tracer/scrubber/frontend/index.html` (new)
4. `/Users/sydneymalek/Desktop/Coding/tracegolf/app.py` (modify)
5. `/Users/sydneymalek/Desktop/Coding/tracegolf/tests/test_frames.py` (new)
6. `/Users/sydneymalek/Desktop/Coding/tracegolf/requirements.txt` (remove streamlit-image-coordinates after verification)

## Verification
1. ✅ All pytest tests pass (existing + new)
2. ✅ Manual drag/scrub: image swaps smoothly, no lag
3. ✅ Click: single anchor appended
4. ✅ Double-click same pixel: two anchors (distinct nonces)
5. ✅ Rerun keeps frame position: slider stays put
6. ✅ Keyboard: arrow keys step frame, no rerun
7. ✅ Generate tracer: works end-to-end from scrubbed/clicked frames
8. ✅ Both manual and auto flows work

## Risks & Fallbacks

**Top Risks (with mitigations):**
1. **`setFrameHeight` not sent or sent too early** → iframe appears as 1px sliver
   - Mitigate: ResizeObserver + img.onload + explicit height post
   
2. **Re-decode full base64 set on every rerun** → visible stutter
   - Mitigate: payload-version guard in JS (rebuild `imgs` only when `frames` identity changes)
   
3. **Nonce/value replay** → duplicate anchor appends
   - Mitigate: mandatory `last_nonce` guard in Python (covered by wrapper design)
   
4. **Memory blowup on long clips** → browser tab unresponsive
   - Mitigate: sliding-window preload threshold (preload current ±30 frames)

**Fallback if declared component proves flaky (Fallback A):**
- Keep native `st.slider` for frame commitment
- Add `components.v1.html` one-way preview strip with client-side live image swap during drag
- User clicks native `number_input` to lock the frame for selection
- Less elegant (two controls) but no handshake risk

**Fallback B (smallest change):**
- Keep `frame_selector` + `streamlit_image_coordinates`
- Replace `st.slider` with `components.v1.html` client-side scrubber that only updates on release
- Native click selection unchanged

## Order of Implementation

1. Write `tracer/frames.py` (encoding helpers)
2. Write `tests/test_frames.py` (TDD)
3. Write `tracer/scrubber/_map.py` (pure coordinate mapping)
4. Write `tracer/scrubber/frontend/index.html` (vanilla JS component)
5. Write `tracer/scrubber/__init__.py` (Python wrapper + declare_component)
6. Update `app.py` (manual_flow, auto_flow, cache, cleanup)
7. Run pytest (verify all tests pass)
8. Manual smoke tests (drag, click, keyboard, rerun)
9. Update `requirements.txt` (remove streamlit-image-coordinates)
