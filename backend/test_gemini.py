import os
from io import BytesIO

from PIL import Image
from dotenv import load_dotenv
from google import genai
from google.genai.types import GenerateContentConfig, Modality


def main() -> None:
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("Missing GEMINI_API_KEY environment variable.")

    client = genai.Client(api_key=api_key)

    if os.environ.get("LIST_MODELS") == "1":
        for model in client.models.list():
            name = getattr(model, "name", "")
            methods = getattr(model, "supported_methods", None)
            if methods:
                print(f"{name} :: {methods}")
            else:
                print(name)
        return

    prompt = (
        "Create a clean technical diagram of a turbofan engine in cross-section. "
        "Highlight the compressor section in red and annotate \"RPM oscillation observed\". "
        "Include a small inset showing a time-series RPM oscillation (line chart). "
        "Style: schematic engineering drawing, white background, labels legible."
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash-image",
        contents=prompt,
        config=GenerateContentConfig(
            response_modalities=[Modality.TEXT, Modality.IMAGE],
        ),
    )

    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            image = Image.open(BytesIO(part.inline_data.data))
            image.save("annotated_diagram.png")
            print("Saved: annotated_diagram.png")
            return

    raise SystemExit("No image data returned.")


if __name__ == "__main__":
    main()
