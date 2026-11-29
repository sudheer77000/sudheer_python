"""detoxify + torch: raw toxicity scores, no Guardrails (cells 42-45).

Install: pip install -r requirements/05_detoxify.txt
Usage:   python 05_detoxify.py
         python 05_detoxify.py --reset   (delete a corrupt cached checkpoint first)
"""
import argparse
from pathlib import Path

import common  # noqa: F401
import torch
from detoxify import Detoxify

CHECKPOINT = (
    Path(torch.hub.get_dir()) / "checkpoints" / "unbiased-albert-c8519128.ckpt"
)


def reset_checkpoint():
    if CHECKPOINT.exists():
        print("File size:", CHECKPOINT.stat().st_size, "bytes")
        CHECKPOINT.unlink()
        print("Old checkpoint deleted!")
    else:
        print("Checkpoint not found in default cache.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true")
    if parser.parse_args().reset:
        reset_checkpoint()

    model = Detoxify("unbiased-small", device="cpu")
    print("Model loaded successfully!")
    for label, score in model.predict("This movie is amazing.").items():
        print(f"{label:16} {score:.6f}")


if __name__ == "__main__":
    main()
