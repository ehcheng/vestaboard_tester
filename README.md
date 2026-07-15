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
uvicorn vestaboard_tester.app:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>. Keep the board and browser in the same video frame, choose a physical settle time (5 seconds is the default), and select **Start test**. A complete 64-state run takes roughly 6 minutes.

Do not run below 4 seconds. Local API readback reports the controller's requested matrix before every physical Bit has necessarily stopped moving. Faster writes can outrun the mechanism and build a queue that appears to stall on one character.

To control the tester from another computer on the same trusted LAN, bind it to all of this Mac's interfaces:

```bash
uvicorn vestaboard_tester.app:app --host 0.0.0.0 --port 8000
```

Open `http://<this-mac-lan-ip>:8000` on the other computer. The Vestaboard API key stays on the server and is never sent to the browser. However, the app has no user login, so every device that can reach port 8000 can drive the board. Do not expose or forward this port to the internet or an untrusted network.

Controls: Space starts/pauses, arrow keys step, and R replays the current frame. Export the timestamped JSON log after recording to correlate video time with expected states and any failed writes.

## Test sequence

The default pass uses the 64 physical character states: codes 0–69 excluding unsupported gaps 43, 45, 51, 57, 58, and 61. It includes the Flagship degree character and seven color states. Semantic codes 70/71 are intentionally excluded because they are not distinct, consistently Local-API-addressable physical wheel positions.

API readback verifies the controller's intended layout. It cannot detect a physical flap that failed to move; that is what the video is for.

## Development

```bash
ruff check .
pytest
```
