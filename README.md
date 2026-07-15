# Vestaboard Bit Character Tester

A local, camera-friendly diagnostic that sends every physical Vestaboard character state to all 132 Bits. Each frame advances only after the Local API reports the requested 6×22 matrix.

## Setup

Requires Python 3.11+ and a Vestaboard Local API subscription/key.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
```

Edit `.env` with the board's reserved numeric IPv4 address and Local API key. Then run:

```bash
uvicorn vestaboard_tester.app:app --reload
```

Open <http://127.0.0.1:8000>. Keep the board and browser in the same video frame, choose a physical settle time (5 seconds is the default), and select **Start test**. A complete 64-state run takes roughly 6 minutes.

Do not run below 4 seconds. Local API readback reports the controller's requested matrix before every physical Bit has necessarily stopped moving. Faster writes can outrun the mechanism and build a queue that appears to stall on one character.

Keep Uvicorn bound to `127.0.0.1` as shown. The app can drive the physical board and does not add its own authentication layer; do not expose it on `0.0.0.0` or a LAN interface.

Controls: Space starts/pauses, arrow keys step, and R replays the current frame. Export the timestamped JSON log after recording to correlate video time with expected states and any failed writes.

## Test sequence

The default pass uses the 64 physical character states: codes 0–69 excluding unsupported gaps 43, 45, 51, 57, 58, and 61. It includes the Flagship degree character and seven color states. Semantic codes 70/71 are intentionally excluded because they are not distinct, consistently Local-API-addressable physical wheel positions.

API readback verifies the controller's intended layout. It cannot detect a physical flap that failed to move; that is what the video is for.

## Development

```bash
ruff check .
pytest
```
