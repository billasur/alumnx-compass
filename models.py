"""Fetch the pinned encoder. Network access is unnecessary for inference."""

from pathlib import Path
import hashlib, subprocess

ROOT = Path(__file__).resolve().parent / "weights"
REV = "751bff37182d3f1213fa05d7196b954e230abad9"
FILES = {
    "search.json": (
        "tokenizer.json",
        "da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0",
    ),
    "search.onnx": (
        "onnx/model_quantized.onnx",
        "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1",
    ),
}
if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    for name, (path, digest) in FILES.items():
        target = ROOT / name
        if not target.exists():
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--retry",
                    "3",
                    "--max-time",
                    "180",
                    f"https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/{REV}/{path}",
                    "-o",
                    str(target),
                ],
                check=True,
            )
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            target.unlink()
            raise ValueError(f"Weight verification failed for {name}")
