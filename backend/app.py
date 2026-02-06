from fastapi import FastAPI, UploadFile, File
import pandas as pd
try:
    from .anomaly import detect_anomalies
    from .gemini_client import client, API_KEY
except ImportError:
    # Allow running as a script from the backend directory (e.g., uvicorn app:app)
    from anomaly import detect_anomalies
    from gemini_client import client, API_KEY
import base64
import json
from datetime import datetime
from pathlib import Path
from google.genai import types

app = FastAPI()

# Structured schema we expect from Gemini (example)
ANOMALY_SCHEMA = {
  "type": "object",
  "properties": {
    "anomaly_type": {"type": "string"},
    "affected_system": {"type": "string"},
    "possible_causes": {"type": "array", "items": {"type": "string"}},
    "safety_risk_level": {"type": "string"},
    "recommended_followup": {"type": "array", "items": {"type": "string"}}
  },
  "required": ["anomaly_type","affected_system"]
}

@app.post("/analyze")
async def analyze(file: UploadFile = File(...), include_image: bool = False):
    # read CSV
    df = pd.read_csv(file.file)
    # detect anomalies (airspeed used as example)
    segs = detect_anomalies(df, col='airspeed', z_thresh=2.0)
    if not segs:
        return {"status":"ok","anomalies":[], "explanation":"No anomalies detected by z-score"}
    # pick first segment for demo
    s0, s1 = segs[0]
    s0_i, s1_i = int(s0), int(s1)
    segment = df.iloc[s0_i:s1_i + 1].to_dict(orient='list')
    # Build a prompt for Gemini
    prompt = {
      "system": "You are an aerospace flight safety engineer.",
      "task": "Interpret the following telemetry segment and provide a structured JSON report using the schema: " + json.dumps(ANOMALY_SCHEMA),
      "telemetry_segment": segment,
      "phase_of_flight": "climb"
    }
    # call Gemini (pseudo-code)
    gem_response = call_gemini_structured(prompt)
    # call Nano Banana to generate a diagram (pseudo)
    image_b64, image_path = call_nano_banana_image(
        prompt,
        highlight="engine/compressor",
        include_base64=include_image,
    )
    response = {
        "anomaly_index": [s0_i, s1_i],
        "gemini": gem_response,
        "image_path": image_path,
    }
    if include_image:
        response["image"] = image_b64
    return response

# --- pseudo-implementations - replace with actual SDK calls per docs ---
def call_gemini_structured(prompt):
    if client is None or not API_KEY:
        raise RuntimeError("Gemini client is not configured. Set GEMINI_API_KEY.")

    contents = (
        "Given the telemetry segment below, return ONLY a JSON object matching the schema.\n\n"
        f"Telemetry segment: {json.dumps(prompt['telemetry_segment'])}\n"
        f"Phase of flight: {prompt.get('phase_of_flight', 'unknown')}"
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction="You are an aerospace flight safety engineer.",
            response_mime_type="application/json",
            response_schema=ANOMALY_SCHEMA,
            temperature=0.2,
        ),
    )

    try:
        return json.loads(response.text)
    except Exception:
        return {"raw": response.text}

def call_nano_banana_image(prompt, highlight="compressor", include_base64=False):
    if client is None or not API_KEY:
        raise RuntimeError("Gemini client is not configured. Set GEMINI_API_KEY.")

    image_prompt = (
        "Create a clean technical diagram of a turbofan engine in cross-section. "
        "Highlight the compressor section in red and annotate \"RPM oscillation observed\". "
        "Include a small inset showing a time-series RPM oscillation (line chart). "
        "Style: schematic engineering drawing, white background, labels legible."
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash-image",
        contents=image_prompt,
        config=types.GenerateContentConfig(
            response_modalities=[types.Modality.TEXT, types.Modality.IMAGE],
        ),
    )

    candidates = getattr(response, "candidates", []) or []
    if not candidates:
        return None, None

    parts = getattr(candidates[0].content, "parts", []) or []
    for part in parts:
        if part.inline_data is not None:
            image_bytes = part.inline_data.data
            image_b64 = None
            if include_base64:
                image_b64 = base64.b64encode(image_bytes).decode("utf-8")

            outputs_dir = Path(__file__).resolve().parent / "outputs"
            outputs_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"annotated_diagram_{timestamp}.png"
            image_path = outputs_dir / filename
            image_path.write_bytes(image_bytes)

            return image_b64, str(image_path)

    return None, None
