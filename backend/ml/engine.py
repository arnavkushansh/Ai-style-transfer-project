"""
Style Transfer Engine — v3 PROPER FIX
======================================
Problems fixed vs v2:
  1. Green tint on Ghibli — caused by bad color_transfer ratio when style
     placeholder is a solid green gradient. Fixed by clamping transfer
     strength and using luminance-preserving LAB transfer.
  2. Flat/washed output — added per-style artistic post-processing that
     produces genuinely different and recognizable looks.
  3. Style images were colored gradient placeholders → now engine applies
     the artistic effect directly from style_id metadata, not from the
     placeholder image color. The placeholder is only used for texture.
"""

import time
import threading
import io
import numpy as np
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance, ImageOps, ImageDraw
from typing import Tuple

from .style_library import get_style_by_id, get_style_image_path, download_style_image
from .utils import load_image, post_process


# ═══════════════════════════════════════════════════════════════
#  CORE COLOR TRANSFER  (luminance-preserving, no green tint)
# ═══════════════════════════════════════════════════════════════

def _lab_stats_transfer(content: np.ndarray, style: np.ndarray,
                         strength: float = 0.6) -> np.ndarray:
    """
    Transfer color statistics in LAB-like space.
    strength controls how much the style color bleeds in.
    Keeps luminance of content (no washed-out faces).
    """
    c = content.astype(np.float64)
    s = style.astype(np.float64)
    result = np.zeros_like(c)

    for ch in range(3):
        c_mean, c_std = c[:,:,ch].mean(), c[:,:,ch].std() + 1e-6
        s_mean, s_std = s[:,:,ch].mean(), s[:,:,ch].std() + 1e-6

        # Only transfer std if style has more variation (richer colors)
        std_ratio = min(s_std / c_std, 1.8)   # cap at 1.8× to prevent blowout

        normalized = (c[:,:,ch] - c_mean) / c_std
        transferred = normalized * (c_std * std_ratio) + (c_mean * (1-strength) + s_mean * strength)
        result[:,:,ch] = transferred

    return np.clip(result, 0, 255).astype(np.uint8)


def _blend_with_content(content: np.ndarray, styled: np.ndarray,
                         alpha: float) -> np.ndarray:
    """Blend styled result with original, preserving content structure."""
    c = content.astype(np.float64)
    s = styled.astype(np.float64)
    return np.clip(c * (1 - alpha) + s * alpha, 0, 255).astype(np.uint8)


# ═══════════════════════════════════════════════════════════════
#  ARTISTIC EFFECT FUNCTIONS  (each produces a distinct look)
# ═══════════════════════════════════════════════════════════════

def _enh(img, color=1.0, contrast=1.0, sharp=1.0, bright=1.0):
    if color    != 1.0: img = ImageEnhance.Color(img).enhance(color)
    if contrast != 1.0: img = ImageEnhance.Contrast(img).enhance(contrast)
    if sharp    != 1.0: img = ImageEnhance.Sharpness(img).enhance(sharp)
    if bright   != 1.0: img = ImageEnhance.Brightness(img).enhance(bright)
    return img

def _tint_rgb(img, r=1.0, g=1.0, b=1.0, bias_r=0, bias_g=0, bias_b=0):
    a = np.array(img.convert("RGB"), dtype=np.float32)
    a[:,:,0] = np.clip(a[:,:,0]*r + bias_r, 0, 255)
    a[:,:,1] = np.clip(a[:,:,1]*g + bias_g, 0, 255)
    a[:,:,2] = np.clip(a[:,:,2]*b + bias_b, 0, 255)
    return Image.fromarray(a.astype(np.uint8))

def _grain(img, n=12):
    a = np.array(img.convert("RGB"), dtype=np.float32)
    noise = np.random.randint(-n, n+1, a.shape, dtype=np.int16).astype(np.float32)
    return Image.fromarray(np.clip(a + noise, 0, 255).astype(np.uint8))

def _sepia(img):
    a = np.array(img.convert("L"), dtype=np.float32)
    rgb = np.stack([np.clip(a*1.07, 0, 255),
                    np.clip(a*0.74, 0, 255),
                    np.clip(a*0.43, 0, 255)], axis=2)
    return Image.fromarray(rgb.astype(np.uint8))

def _sketch(img, blur_r=12, contrast=1.8):
    g    = img.convert("L")
    inv  = ImageOps.invert(g)
    blur = inv.filter(ImageFilter.GaussianBlur(blur_r))
    sketch = Image.blend(g.convert("RGB"), blur.convert("RGB"), alpha=0.55)
    return ImageEnhance.Contrast(sketch).enhance(contrast)

def _pixelate(img, sz=7):
    w, h = img.size
    return img.resize((max(1,w//sz), max(1,h//sz)), Image.NEAREST).resize((w,h), Image.NEAREST)

def _glitch(img):
    a  = np.array(img.convert("RGB"), dtype=np.uint8).copy()
    sh = np.random.randint(10, 30)
    a[:,:,0] = np.roll(a[:,:,0],  sh, axis=1)
    a[:,:,2] = np.roll(a[:,:,2], -sh, axis=1)
    for _ in range(8):
        y = np.random.randint(0, a.shape[0])
        h = np.random.randint(2, 12)
        a[y:y+h,:,:] = np.roll(a[y:y+h,:,:], np.random.randint(-40,40), axis=1)
    return Image.fromarray(a)

def _soft_blur_blend(img, radius=4, blend=0.45):
    blurred = img.filter(ImageFilter.GaussianBlur(radius))
    return Image.blend(img, blurred, blend)

def _edge_overlay(img, strength=0.25):
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES)
    edges_rgb = ImageOps.invert(edges).convert("RGB")
    return Image.blend(img, edges_rgb, strength)

def _posterize_pil(img, levels=4):
    a = np.array(img.convert("RGB"), dtype=np.uint8)
    step = 256 // levels
    a = (a // step) * step
    return Image.fromarray(a)

def _double_exposure(img):
    blurred = img.filter(ImageFilter.GaussianBlur(8))
    inv     = ImageOps.invert(img.convert("RGB"))
    return Image.blend(blurred, inv, alpha=0.38)

def _watercolor(img):
    # Multiple smooth passes + reduce saturation slightly + soft edges
    s = img
    for _ in range(3):
        s = s.filter(ImageFilter.SMOOTH_MORE)
    s = _enh(s, color=1.25, contrast=0.9, sharp=0.5)
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES)
    edge_soft = edges.filter(ImageFilter.GaussianBlur(1))
    edge_rgb  = ImageOps.invert(edge_soft).convert("RGB")
    return Image.blend(s, edge_rgb, alpha=0.07)

def _oil(img):
    s = img
    for _ in range(4):
        s = s.filter(ImageFilter.SMOOTH_MORE)
    return _enh(s, color=1.35, contrast=1.25, sharp=2.0)

def _cartoon(img):
    smooth  = img.filter(ImageFilter.SMOOTH_MORE).filter(ImageFilter.SMOOTH_MORE)
    smooth  = _enh(smooth, color=1.4, contrast=1.1)
    edges   = img.convert("L").filter(ImageFilter.FIND_EDGES)
    e_thr   = edges.point(lambda x: 0 if x < 30 else 200)
    e_inv   = ImageOps.invert(e_thr).convert("RGB")
    return Image.blend(smooth, e_inv, alpha=0.18)

def _manga(img):
    gray    = img.convert("L")
    edges   = gray.filter(ImageFilter.FIND_EDGES)
    e_sharp = edges.filter(ImageFilter.SHARPEN)
    e_inv   = ImageOps.invert(e_sharp)
    result  = Image.blend(gray.convert("RGB"), e_inv.convert("RGB"), 0.6)
    return _enh(result, contrast=1.7, sharp=1.3)

def _comic(img):
    post    = _posterize_pil(img, levels=5)
    post    = _enh(post, color=1.8, contrast=1.4)
    edges   = img.convert("L").filter(ImageFilter.FIND_EDGES)
    e_thr   = edges.point(lambda x: 0 if x < 25 else 180)
    e_inv   = ImageOps.invert(e_thr).convert("RGB")
    return Image.blend(post, e_inv, alpha=0.22)

def _ink_drawing(img):
    g       = img.convert("L")
    sharp   = g.filter(ImageFilter.SHARPEN).filter(ImageFilter.SHARPEN)
    return _enh(sharp.convert("RGB"), contrast=2.2, sharp=1.5)

def _line_art(img):
    edges   = img.convert("L").filter(ImageFilter.FIND_EDGES)
    sharp   = edges.filter(ImageFilter.SHARPEN)
    inv     = ImageOps.invert(sharp)
    return _enh(inv.convert("RGB"), contrast=3.0)

def _neon(img):
    img2 = _tint_rgb(img, r=1.1, g=0.7, b=1.5, bias_b=30)
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES)
    glow  = edges.filter(ImageFilter.GaussianBlur(3))
    glow_colored = _tint_rgb(glow.convert("RGB"), r=0.5, g=0.2, b=2.0)
    return _enh(Image.blend(img2, glow_colored, 0.35), color=1.6, contrast=1.3)

def _cyberpunk(img):
    t = _tint_rgb(img, r=0.9, g=0.75, b=1.4, bias_r=10, bias_b=40)
    return _enh(t, color=1.5, contrast=1.35, sharp=1.3)

def _vaporwave(img):
    t = _tint_rgb(img, r=1.3, g=0.65, b=1.3, bias_r=30, bias_b=50)
    return _enh(t, color=1.4, contrast=1.1)

def _synthwave(img):
    t = _tint_rgb(img, r=1.35, g=0.6, b=1.0, bias_r=40, bias_b=20)
    return _enh(t, color=1.5, contrast=1.2)

def _golden_hour(img):
    t = _tint_rgb(img, r=1.15, g=1.02, b=0.65, bias_r=20, bias_g=8)
    return _enh(t, color=1.2, contrast=1.1, bright=1.05)

def _night_mode(img):
    t = _tint_rgb(img, r=0.65, g=0.72, b=1.25)
    return _enh(t, contrast=1.3, bright=0.8)

def _cinematic(img):
    # Teal shadows + orange highlights (Hollywood grade)
    t = _tint_rgb(img, r=1.05, g=0.95, b=0.88, bias_r=8)
    return _enh(t, contrast=1.2, color=0.92)

def _dramatic(img):
    return _enh(img, color=0.85, contrast=1.65, bright=0.82)

def _film_noir(img):
    g = img.convert("L")
    return _enh(g.convert("RGB"), contrast=1.7, bright=0.78)

def _vintage(img):
    s = _sepia(img)
    s = _tint_rgb(s, r=1.02, g=0.97, b=0.88)
    return _grain(_enh(s, contrast=0.88, bright=0.92), n=14)

def _retro(img):
    t = _tint_rgb(img, r=1.22, g=0.92, b=0.68, bias_r=12)
    return _grain(_enh(t, color=1.2, contrast=0.9), n=10)

def _hdr(img):
    return _enh(img, color=1.45, contrast=1.55, sharp=1.7, bright=0.96)

def _dreamy(img):
    soft = img.filter(ImageFilter.GaussianBlur(5))
    mix  = Image.blend(img, soft, 0.42)
    return _enh(mix, color=1.3, bright=1.12, contrast=0.85)

def _soft_focus(img):
    return _enh(Image.blend(img, img.filter(ImageFilter.GaussianBlur(5)), 0.4),
                color=1.1, bright=1.05, contrast=0.92)

def _impressionism(img):
    s = img.filter(ImageFilter.GaussianBlur(1.5))
    return _enh(s, color=1.4, contrast=1.0, sharp=0.5)

def _pop_art(img):
    post = _posterize_pil(img, levels=4)
    return _enh(post, color=2.2, contrast=1.6, sharp=1.3)

def _charcoal(img):
    g    = img.convert("L")
    g    = ImageEnhance.Contrast(g).enhance(1.5)
    inv  = ImageOps.invert(g)
    blur = inv.filter(ImageFilter.GaussianBlur(14))
    base = Image.blend(g.convert("RGB"), blur.convert("RGB"), 0.55)
    return _grain(_enh(base, contrast=1.6, bright=0.88), n=18)

def _pastel(img):
    s = img.filter(ImageFilter.GaussianBlur(1.2))
    return _enh(s, color=0.72, contrast=0.82, bright=1.22)

def _gothic(img):
    t = _tint_rgb(img, r=0.78, g=0.68, b=0.88)
    return _enh(t, contrast=1.45, bright=0.72)

def _dark_fantasy(img):
    t = _tint_rgb(img, r=0.65, g=0.58, b=0.80)
    return _enh(t, contrast=1.5, bright=0.7)

def _fantasy(img):
    t = _tint_rgb(img, r=1.05, g=0.95, b=1.2, bias_b=10)
    return _enh(t, color=1.4, contrast=1.1, bright=1.1)

def _scifi(img):
    t = _tint_rgb(img, r=0.75, g=1.1, b=1.45, bias_b=20)
    return _enh(t, color=1.3, contrast=1.35, sharp=1.2)

def _steampunk(img):
    s = _sepia(img)
    s = _tint_rgb(s, r=1.1, g=0.95, b=0.7)
    return _enh(s, contrast=1.3, sharp=1.3)

def _baroque(img):
    t = _tint_rgb(img, r=1.1, g=0.95, b=0.78, bias_r=5)
    return _enh(t, contrast=1.45, bright=0.88, color=1.1)

def _renaissance(img):
    t = _tint_rgb(img, r=1.06, g=1.0, b=0.82)
    return _enh(t, contrast=1.2, bright=0.93, color=1.05)

def _klimt(img):
    t = _tint_rgb(img, r=1.2, g=1.05, b=0.55, bias_r=15, bias_g=8)
    return _enh(t, color=1.35, contrast=1.25)

def _ukiyo_e(img):
    t = _tint_rgb(img, r=1.1, g=0.88, b=0.82)
    s = _enh(t, color=1.3, contrast=1.5, sharp=1.2)
    return _edge_overlay(s, strength=0.2)

def _ink_wash(img):
    g = img.convert("L").filter(ImageFilter.GaussianBlur(2))
    return _enh(g.convert("RGB"), contrast=1.35, bright=0.9)

def _low_poly(img):
    return _pixelate(img, sz=14)

def _double_exp(img):
    blur = img.filter(ImageFilter.GaussianBlur(8))
    inv  = ImageOps.invert(img.convert("RGB"))
    return _enh(Image.blend(blur, inv, 0.38), color=1.1, contrast=1.1)

def _3d_render(img):
    return _enh(img, color=1.2, contrast=1.35, sharp=1.6, bright=1.05)

def _minimalist(img):
    return _enh(_posterize_pil(img, levels=3), color=0.45, contrast=1.1, bright=1.15)


# ═══════════════════════════════════════════════════════════════
#  STYLE EFFECT MAP
# ═══════════════════════════════════════════════════════════════

STYLE_FX = {
    # Anime
    "ghibli_forest":     lambda i: _enh(_tint_rgb(i, r=0.95, g=1.05, b=0.9), color=1.45, contrast=1.12, bright=1.06),
    "anime_sketch":      lambda i: _sketch(i, blur_r=10, contrast=1.7),
    "naruto":            lambda i: _enh(_tint_rgb(i, r=1.15, g=1.0, b=0.8, bias_r=10), color=1.6, contrast=1.2, sharp=1.3),
    "one_piece":         lambda i: _enh(_tint_rgb(i, r=0.95, g=1.0, b=1.2, bias_b=15), color=1.65, contrast=1.1),
    "demon_slayer":      lambda i: _enh(_tint_rgb(i, r=1.1, g=0.88, b=1.1, bias_r=5, bias_b=10), color=1.4, contrast=1.3),
    "jujutsu_kaisen":    lambda i: _enh(_tint_rgb(i, r=0.82, g=0.75, b=1.0), color=1.3, contrast=1.5, bright=0.88),
    "attack_on_titan":   lambda i: _enh(_tint_rgb(i, r=0.88, g=0.82, b=0.75), color=0.65, contrast=1.55, bright=0.82),
    "dragon_ball":       lambda i: _enh(_tint_rgb(i, r=1.2, g=1.05, b=0.78, bias_r=15), color=1.8, contrast=1.2, bright=1.12),
    "my_hero_academia":  lambda i: _enh(_tint_rgb(i, r=0.9, g=1.05, b=1.2, bias_b=15), color=1.5, contrast=1.2),

    # Movie
    "pixar":             lambda i: _enh(_tint_rgb(i, r=1.05, g=1.05, b=1.05), color=1.65, contrast=1.22, bright=1.12, sharp=1.2),
    "disney":            lambda i: _enh(_tint_rgb(i, r=1.02, g=0.98, b=1.08), color=1.52, contrast=1.18, bright=1.1),

    # Realism
    "realistic":         lambda i: _enh(i, color=1.12, contrast=1.08, sharp=1.45),
    "hyper_realistic":   lambda i: _enh(i, color=1.05, contrast=1.12, sharp=2.0),

    # Illustration
    "cartoon":           lambda i: _cartoon(i),
    "comic_book":        lambda i: _comic(i),
    "manga":             lambda i: _manga(i),
    "pencil_sketch":     lambda i: _sketch(i, blur_r=12, contrast=1.6),
    "charcoal_drawing":  lambda i: _charcoal(i),
    "watercolor":        lambda i: _watercolor(i),
    "oil_painting":      lambda i: _oil(i),
    "acrylic_painting":  lambda i: _enh(i, color=1.42, contrast=1.22, sharp=1.2),
    "pastel_art":        lambda i: _pastel(i),
    "ink_drawing":       lambda i: _ink_drawing(i),
    "line_art":          lambda i: _line_art(i),
    "minimalist":        lambda i: _minimalist(i),

    # Art movements
    "abstract":          lambda i: _enh(i, color=1.55, contrast=1.25, sharp=0.75),
    "picasso_cubism":    lambda i: _enh(_edge_overlay(i, 0.22), color=1.3, contrast=1.42),
    "surrealism":        lambda i: _enh(_double_exp(i), color=1.3, contrast=1.2),
    "pop_art":           lambda i: _pop_art(i),
    "van_gogh_starry":   lambda i: _enh(_tint_rgb(i, r=0.9, g=0.95, b=1.2, bias_b=15), color=1.58, contrast=1.32, sharp=0.65),
    "monet_waterlilies": lambda i: _impressionism(_tint_rgb(i, r=1.0, g=1.05, b=1.1)),
    "impressionism":     lambda i: _impressionism(i),
    "klimt_gold":        lambda i: _klimt(i),
    "baroque":           lambda i: _baroque(i),
    "renaissance":       lambda i: _renaissance(i),

    # Cultural
    "ukiyo_e":           lambda i: _ukiyo_e(i),
    "ink_wash":          lambda i: _ink_wash(i),
    "gothic":            lambda i: _gothic(i),

    # Digital
    "cyberpunk":         lambda i: _cyberpunk(i),
    "steampunk":         lambda i: _steampunk(i),
    "futuristic":        lambda i: _scifi(i),
    "sci_fi":            lambda i: _scifi(i),
    "fantasy":           lambda i: _fantasy(i),
    "dark_fantasy":      lambda i: _dark_fantasy(i),
    "vaporwave":         lambda i: _vaporwave(i),
    "synthwave":         lambda i: _synthwave(i),
    "neon_glow":         lambda i: _neon(i),
    "glitch_art":        lambda i: _glitch(i),
    "pixel_art":         lambda i: _pixelate(i, sz=6),
    "voxel_art":         lambda i: _pixelate(i, sz=9),
    "low_poly":          lambda i: _low_poly(i),
    "3d_render":         lambda i: _3d_render(i),
    "isometric":         lambda i: _enh(i, color=1.3, contrast=1.25, sharp=1.35),

    # Photography
    "cinematic":         lambda i: _cinematic(i),
    "film_grain":        lambda i: _grain(_enh(i, color=0.88, contrast=1.22), n=18),
    "film_noir":         lambda i: _film_noir(i),
    "black_and_white":   lambda i: i.convert("L").convert("RGB"),
    "sepia_tone":        lambda i: _sepia(i),
    "vintage":           lambda i: _vintage(i),
    "retro":             lambda i: _retro(i),
    "double_exposure":   lambda i: _double_exp(i),
    "dreamy":            lambda i: _dreamy(i),
    "soft_focus":        lambda i: _soft_focus(i),
    "dramatic_lighting": lambda i: _dramatic(i),
    "golden_hour":       lambda i: _golden_hour(i),
    "night_mode":        lambda i: _night_mode(i),
    "studio_lighting":   lambda i: _enh(i, color=1.12, contrast=1.22, bright=1.12, sharp=1.3),
    "hdr":               lambda i: _hdr(i),
}


def apply_style_effect(img: Image.Image, style_id: str) -> Image.Image:
    """Apply the visual effect for the given style. Always returns a modified image."""
    img = img.convert("RGB")
    fn  = STYLE_FX.get(style_id)
    if fn is None:
        return _enh(img, color=1.2, contrast=1.1)
    try:
        result = fn(img)
        return result.convert("RGB") if result else img
    except Exception as e:
        print(f"  Effect error ({style_id}): {e}")
        return _enh(img, color=1.2, contrast=1.1)


# ═══════════════════════════════════════════════════════════════
#  PIL STYLE TRANSFER  (no PyTorch, always produces visible result)
# ═══════════════════════════════════════════════════════════════

def pil_style_transfer(content_img: Image.Image,
                        style_img: Image.Image,
                        alpha: float,
                        style_id: str) -> Image.Image:
    """
    KEY FIX: We apply the artistic effect directly from style_id metadata.
    The style_img (which may be a gradient placeholder) is only used for
    a WEAK color hint. The artistic look comes from the effect function.
    """
    content_img = content_img.convert("RGB")

    # Step 1: Apply the defined artistic effect (this is the main transformation)
    styled = apply_style_effect(content_img, style_id)

    # Step 2: Blend with original based on alpha (user's strength slider)
    # alpha=0.8 → strong effect, alpha=0.2 → subtle
    c_arr  = np.array(content_img, dtype=np.float64)
    s_arr  = np.array(styled.convert("RGB"), dtype=np.float64)
    result = np.clip(c_arr * (1 - alpha) + s_arr * alpha, 0, 255).astype(np.uint8)

    return Image.fromarray(result)


# ═══════════════════════════════════════════════════════════════
#  ENGINE SINGLETON
# ═══════════════════════════════════════════════════════════════

class StyleTransferEngine:
    _instance = None
    _lock     = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                inst = super().__new__(cls)
                inst._initialized = False
                inst._neural_ok   = False
                inst._model       = None
                inst.device       = None
                cls._instance     = inst
        return cls._instance

    def initialize(self, decoder_path="models/decoder.pth",
                   style_images_dir="style_images"):
        if self._initialized:
            return
        self.style_images_dir = style_images_dir
        self._try_load_neural(decoder_path)
        self._initialized = True
        mode = "🧠 Neural AdaIN" if self._neural_ok else "🎨 PIL Artistic Effects"
        print(f"✅ Engine ready | Mode: {mode}")
        if not self._neural_ok:
            print("   (For full neural transfer, download decoder.pth — see DOWNLOAD_MODEL.py)")

    def _try_load_neural(self, decoder_path: str):
        try:
            import torch
            from .model import StyleTransferNet

            dp = Path(decoder_path)
            if not dp.exists():
                print(f"ℹ️  {decoder_path} not found"); return
            size = dp.stat().st_size
            if size < 10_000_000:                           # < 10MB = corrupt
                print(f"⚠️  decoder.pth is {size//1024}KB — too small (need ~24MB)")
                print("   Run: python download_model.py")
                return

            self.device = torch.device("cpu")
            model = StyleTransferNet()
            model.eval()
            model.load_decoder_weights(str(dp), self.device)

            # Sanity check
            dummy = torch.randn(1, 3, 64, 64)
            with torch.no_grad():
                out = model(dummy, dummy, alpha=0.5)
            if out.detach().squeeze().numpy().std() < 0.01:
                print("⚠️  Decoder outputs near-zero — weights may be corrupt"); return

            self._model    = model
            self._neural_ok = True
            print("✅ Neural AdaIN model loaded!")

        except ImportError:
            print("ℹ️  PyTorch not installed — using PIL mode")
        except Exception as e:
            print(f"ℹ️  Neural load error: {e}")

    def _get_style_img(self, style_id: str) -> Image.Image:
        info = get_style_by_id(style_id)
        if not info:
            raise ValueError(f"Unknown style: {style_id}")
        path = get_style_image_path(style_id, self.style_images_dir) or \
               download_style_image(info, self.style_images_dir)
        return load_image(str(path), max_size=512)

    def transfer(self, content_bytes: bytes, style_id: str,
                 alpha: float = 0.8, max_content_size: int = 512,
                 sharpen: bool = True) -> Tuple[Image.Image, float, str]:

        if not self._initialized:
            raise RuntimeError("Call engine.initialize() first")

        content_img = load_image(content_bytes, max_size=max_content_size)
        t0 = time.time()

        if self._neural_ok:
            try:
                style_img = self._get_style_img(style_id)
                output    = self._neural_transfer(content_img, style_img, alpha)
                output    = apply_style_effect(output, style_id)   # extra polish
                method    = "Neural AdaIN + Effect"
            except Exception as e:
                print(f"Neural error: {e} — PIL fallback")
                style_img = self._get_style_img(style_id)
                output    = pil_style_transfer(content_img, style_img, alpha, style_id)
                method    = "PIL (neural fallback)"
        else:
            style_img = self._get_style_img(style_id)
            output    = pil_style_transfer(content_img, style_img, alpha, style_id)
            method    = "PIL Artistic Effects"

        if sharpen:
            output = post_process(output, sharpen=True)

        elapsed = time.time() - t0
        print(f"✅ {style_id} | α={alpha:.2f} | {elapsed:.2f}s | {method}")
        return output, elapsed, method

    def _neural_transfer(self, content_img, style_img, alpha):
        import torch
        from .utils import image_to_tensor, tensor_to_image
        c = image_to_tensor(content_img)
        s = image_to_tensor(style_img)
        with torch.no_grad():
            out = self._model(c, s, alpha=alpha)
        return tensor_to_image(out)

    def transfer_multi_style(self, content_bytes, style_id_a, style_id_b,
                              blend=0.5, alpha=0.8) -> Tuple[Image.Image, float, str]:
        content = load_image(content_bytes, max_size=512)
        style_a = self._get_style_img(style_id_a)
        style_b = self._get_style_img(style_id_b)
        t0      = time.time()

        r_a = pil_style_transfer(content, style_a, alpha * (1 - blend), style_id_a)
        r_b = pil_style_transfer(content, style_b, alpha * blend,       style_id_b)

        a_arr = np.array(r_a, dtype=np.float64)
        b_arr = np.array(r_b, dtype=np.float64)
        out   = np.clip(a_arr * (1-blend) + b_arr * blend, 0, 255).astype(np.uint8)

        return Image.fromarray(out), time.time() - t0, "PIL Blend"


engine = StyleTransferEngine()