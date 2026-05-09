"""
Image preprocessing utilities — FIXED
torch/torchvision imports are lazy so the app works even without PyTorch.
"""

import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
from pathlib import Path
from typing import Union
import io
import base64

# ── Lazy torch imports ─────────────────────────────────────────
_torch = None
_transforms = None

def _get_torch():
    global _torch
    if _torch is None:
        import torch
        _torch = torch
    return _torch

def _get_transforms():
    global _transforms
    if _transforms is None:
        from torchvision import transforms
        _transforms = transforms
    return _transforms


# ── Constants ──────────────────────────────────────────────────
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD  = [0.229, 0.224, 0.225]


# ── Core image utilities ───────────────────────────────────────

def load_image(source: Union[str, bytes, Path], max_size: int = 512) -> Image.Image:
    """Load image from file path or bytes, resize to max_size (longest edge)."""
    if isinstance(source, (str, Path)):
        img = Image.open(source).convert("RGB")
    elif isinstance(source, bytes):
        img = Image.open(io.BytesIO(source)).convert("RGB")
    else:
        img = source.convert("RGB")

    w, h = img.size
    if max(w, h) > max_size:
        scale = max_size / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    return img


def image_to_base64(img: Image.Image, fmt: str = "PNG") -> str:
    """Convert PIL Image to base64 string."""
    buf = io.BytesIO()
    img.save(buf, format=fmt, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


# ── PyTorch tensor utilities (only used when torch is available) ──

def image_to_tensor(img: Image.Image):
    """PIL Image → [1, 3, H, W] normalized tensor. Requires torch."""
    torch = _get_torch()
    transforms = _get_transforms()

    to_tensor = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])
    return to_tensor(img).unsqueeze(0)


def tensor_to_image(tensor) -> Image.Image:
    """[1,3,H,W] or [3,H,W] tensor → PIL Image. Requires torch."""
    torch = _get_torch()
    if tensor.dim() == 4:
        tensor = tensor.squeeze(0)
    mean = torch.tensor(IMAGENET_MEAN).view(3, 1, 1)
    std  = torch.tensor(IMAGENET_STD).view(3, 1, 1)
    tensor = (tensor.cpu() * std + mean).clamp(0, 1)
    arr = (tensor.permute(1, 2, 0).numpy() * 255).astype(np.uint8)
    return Image.fromarray(arr)


# ── Post-processing ────────────────────────────────────────────

def post_process(img: Image.Image,
                 sharpen: bool = True,
                 saturate: bool = False) -> Image.Image:
    if sharpen:
        img = ImageEnhance.Sharpness(img).enhance(1.3)
    if saturate:
        img = ImageEnhance.Color(img).enhance(1.1)
    return img
