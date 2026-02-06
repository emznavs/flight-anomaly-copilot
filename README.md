# Flight Anomaly Copilot

Small FastAPI demo that loads telemetry, runs a simple anomaly detector, and calls Gemini for a structured summary and a generated turbofan diagram (saved to disk).

## Structure
- `backend/` FastAPI server and detection logic
- `demo/` sample telemetry CSV

## Quickstart
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
uvicorn backend.app:app --reload
```

If you run from the `backend/` directory instead, use:
```bash
uvicorn app:app --reload
```

## Configuration
- `GEMINI_API_KEY`: API key used by the Gemini SDK (load via `backend/.env` or your shell).

## Endpoints
- `POST /analyze` with a multipart file field named `file` (CSV telemetry). Response fields: `anomaly_index`, `gemini`, `image_path`. Add `?include_image=true` to also return `image` as base64.

Example:
```bash
curl -F "file=@demo/sample_telemetry.csv" http://127.0.0.1:8000/analyze
```

Include base64 image in the response:
```bash
curl -F "file=@demo/sample_telemetry.csv" "http://127.0.0.1:8000/analyze?include_image=true"
```

## Gemini Image Test
Use the standalone script to generate a turbofan diagram image:
```bash
cd backend
python test_gemini.py
```

This writes `annotated_diagram.png` in `backend/`.

## Image Output Location
When `/analyze` finds an anomaly, it saves a timestamped image to:
```
backend/outputs/annotated_diagram_<timestamp>.png
```
