"""Download the model that finds the eyes (43 MB, once). deepghs/anime_eye_detection on Hugging Face, licence OpenRAIL."""
import hashlib, sys, urllib.request
from pathlib import Path

URL = "https://huggingface.co/deepghs/anime_eye_detection/resolve/main/eye_detect_v1.0_s/model.onnx"
SHA256 = "7c5f0259103cc407e2a0f0b047a51271246b9525d27920315295a54367c5c583"
PLACE = Path(__file__).parent / "models" / "eye_detect.onnx"


def main():
    if PLACE.exists():
        print("The eye model is already here.")
        return
    print("Downloading the eye model (43 MB)...")
    with urllib.request.urlopen(URL) as answer:
        data = answer.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        sys.exit("The download is not the file that was expected, so it was not kept. Try again later.")
    PLACE.parent.mkdir(exist_ok=True)
    PLACE.write_bytes(data)
    print("Done.")


if __name__ == "__main__":
    main()
