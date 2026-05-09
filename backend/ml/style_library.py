"""
Style Library — All 60 Styles
Covers every style requested: anime, ghibli, naruto, one piece, demon slayer,
pixar, disney, realistic, hyper realistic, cartoon, comic book, manga, sketch,
pencil sketch, charcoal, watercolor, oil painting, acrylic, pastel, ink, line art,
minimalist, abstract, cubism, surrealism, pop art, vintage, retro, cyberpunk,
steampunk, futuristic, sci-fi, fantasy, dark fantasy, gothic, baroque, renaissance,
impressionism, low poly, 3d render, isometric, pixel art, voxel art, neon glow,
hdr, cinematic, film grain, b&w, sepia, glitch, double exposure, dreamy,
soft focus, dramatic lighting, golden hour, night mode, studio lighting
"""

from pathlib import Path
from typing import Optional
import json
import os
import io

try:
    import requests
    _REQUESTS_OK = True
except ImportError:
    _REQUESTS_OK = False

from PIL import Image
import numpy as np


STYLES = [
    # ── Anime ─────────────────────────────────────────────────────
    {"id": "ghibli_forest",     "name": "Ghibli Forest",       "category": "anime",        "emoji": "🌿", "color": "#7bc67e",
     "description": "Studio Ghibli's lush painterly forest aesthetic",
     "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/5e/Monet_-_Water_Lilies.jpg/256px-Monet_-_Water_Lilies.jpg"},
    {"id": "anime_sketch",      "name": "Anime Sketch",         "category": "anime",        "emoji": "✏️", "color": "#b0c4de",
     "description": "Clean anime line art with cel-shading", "url": ""},
    {"id": "naruto",            "name": "Naruto",               "category": "anime",        "emoji": "🍜", "color": "#ff9800",
     "description": "Bold orange Naruto universe aesthetic", "url": ""},
    {"id": "one_piece",         "name": "One Piece",            "category": "anime",        "emoji": "🏴‍☠️", "color": "#2196f3",
     "description": "Vibrant One Piece manga color style", "url": ""},
    {"id": "demon_slayer",      "name": "Demon Slayer",         "category": "anime",        "emoji": "🔥", "color": "#e91e63",
     "description": "Kimetsu no Yaiba vivid action style", "url": ""},
    {"id": "jujutsu_kaisen",    "name": "Jujutsu Kaisen",       "category": "anime",        "emoji": "💜", "color": "#673ab7",
     "description": "Dark moody cursed energy aesthetic", "url": ""},
    {"id": "attack_on_titan",   "name": "Attack on Titan",      "category": "anime",        "emoji": "⚔️", "color": "#795548",
     "description": "Gritty desaturated AoT color grading", "url": ""},
    {"id": "dragon_ball",       "name": "Dragon Ball",          "category": "anime",        "emoji": "🐉", "color": "#ff5722",
     "description": "Bright energetic Dragon Ball Z style", "url": ""},
    {"id": "my_hero_academia",  "name": "My Hero Academia",     "category": "anime",        "emoji": "🦸", "color": "#00bcd4",
     "description": "Colorful superhero MHA aesthetic", "url": ""},

    # ── Movies ────────────────────────────────────────────────────
    {"id": "pixar",             "name": "Pixar",                "category": "movie",        "emoji": "🎬", "color": "#4caf50",
     "description": "Glossy 3D Pixar animation style", "url": ""},
    {"id": "disney",            "name": "Disney",               "category": "movie",        "emoji": "🏰", "color": "#9c27b0",
     "description": "Classic Disney vibrant fairytale colors", "url": ""},

    # ── Realism ───────────────────────────────────────────────────
    {"id": "realistic",         "name": "Realistic",            "category": "realism",      "emoji": "📸", "color": "#9e9e9e",
     "description": "Photorealistic enhancement", "url": ""},
    {"id": "hyper_realistic",   "name": "Hyper Realistic",      "category": "realism",      "emoji": "🔬", "color": "#607d8b",
     "description": "Ultra-sharp hyper realistic detail", "url": ""},

    # ── Illustration ──────────────────────────────────────────────
    {"id": "cartoon",           "name": "Cartoon",              "category": "illustration", "emoji": "😄", "color": "#ffeb3b",
     "description": "Fun cartoon with clean outlines", "url": ""},
    {"id": "comic_book",        "name": "Comic Book",           "category": "illustration", "emoji": "💥", "color": "#f44336",
     "description": "Bold Marvel/DC comic book style", "url": ""},
    {"id": "manga",             "name": "Manga",                "category": "illustration", "emoji": "📖", "color": "#455a64",
     "description": "Japanese manga black and white style", "url": ""},
    {"id": "pencil_sketch",     "name": "Pencil Sketch",        "category": "illustration", "emoji": "📝", "color": "#bdbdbd",
     "description": "Realistic graphite pencil drawing", "url": ""},
    {"id": "charcoal_drawing",  "name": "Charcoal Drawing",     "category": "illustration", "emoji": "🖤", "color": "#424242",
     "description": "Dramatic charcoal sketch", "url": ""},
    {"id": "watercolor",        "name": "Watercolor",           "category": "illustration", "emoji": "💧", "color": "#b3e5fc",
     "description": "Soft flowing watercolor", "url": ""},
    {"id": "oil_painting",      "name": "Oil Painting",         "category": "illustration", "emoji": "🎨", "color": "#d7a05a",
     "description": "Rich textured oil paint", "url": ""},
    {"id": "acrylic_painting",  "name": "Acrylic Painting",     "category": "illustration", "emoji": "🖌️", "color": "#ff7043",
     "description": "Bright bold acrylic colors", "url": ""},
    {"id": "pastel_art",        "name": "Pastel Art",           "category": "illustration", "emoji": "🌸", "color": "#f8bbd0",
     "description": "Soft dreamy pastel colors", "url": ""},
    {"id": "ink_drawing",       "name": "Ink Drawing",          "category": "illustration", "emoji": "🖊️", "color": "#37474f",
     "description": "Bold pen and ink illustration", "url": ""},
    {"id": "line_art",          "name": "Line Art",             "category": "illustration", "emoji": "〰️", "color": "#e0e0e0",
     "description": "Clean minimal line illustration", "url": ""},
    {"id": "minimalist",        "name": "Minimalist",           "category": "illustration", "emoji": "⬜", "color": "#eceff1",
     "description": "Simple clean minimalist style", "url": ""},

    # ── Art Movements ─────────────────────────────────────────────
    {"id": "abstract",          "name": "Abstract",             "category": "painting",     "emoji": "🌀", "color": "#e040fb",
     "description": "Non-representational abstract art", "url": ""},
    {"id": "picasso_cubism",    "name": "Cubism",               "category": "painting",     "emoji": "🔷", "color": "#ff8a65",
     "description": "Picasso-inspired cubist geometric forms",
     "url": ""},
    {"id": "surrealism",        "name": "Surrealism",           "category": "painting",     "emoji": "🌊", "color": "#80deea",
     "description": "Salvador Dalí dreamlike surrealist style", "url": ""},
    {"id": "pop_art",           "name": "Pop Art",              "category": "painting",     "emoji": "💥", "color": "#ff1744",
     "description": "Warhol-inspired bold flat pop art", "url": ""},
    {"id": "van_gogh_starry",   "name": "Van Gogh",             "category": "painting",     "emoji": "🌌", "color": "#1a237e",
     "description": "Van Gogh swirling brushstrokes",
     "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/ea/Van_Gogh_-_Starry_Night_-_Google_Art_Project.jpg/256px-Van_Gogh_-_Starry_Night_-_Google_Art_Project.jpg"},
    {"id": "monet_waterlilies", "name": "Monet",                "category": "painting",     "emoji": "🌸", "color": "#80cbc4",
     "description": "Monet impressionist soft brushwork",
     "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/aa/Claude_Monet_-_Water_Lilies_-_1906%2C_Ryerson.jpg/256px-Claude_Monet_-_Water_Lilies_-_1906%2C_Ryerson.jpg"},
    {"id": "impressionism",     "name": "Impressionism",        "category": "painting",     "emoji": "🌅", "color": "#ffe082",
     "description": "Loose impressionist brushstrokes", "url": ""},
    {"id": "klimt_gold",        "name": "Klimt Gold",           "category": "painting",     "emoji": "✨", "color": "#ffd54f",
     "description": "Gustav Klimt ornate golden patterns", "url": ""},
    {"id": "baroque",           "name": "Baroque",              "category": "painting",     "emoji": "🏛️", "color": "#8d6e63",
     "description": "Rich dramatic Baroque painting style", "url": ""},
    {"id": "renaissance",       "name": "Renaissance",          "category": "painting",     "emoji": "🎭", "color": "#a5d6a7",
     "description": "Classical Renaissance portrait style", "url": ""},

    # ── Cultural ──────────────────────────────────────────────────
    {"id": "ukiyo_e",           "name": "Ukiyo-e",              "category": "cultural",     "emoji": "🗻", "color": "#ef9a9a",
     "description": "Japanese woodblock print style",
     "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0d/Great_Wave_off_Kanagawa2.jpg/256px-Great_Wave_off_Kanagawa2.jpg"},
    {"id": "ink_wash",          "name": "Chinese Ink Wash",     "category": "cultural",     "emoji": "🖌️", "color": "#b0bec5",
     "description": "Traditional Chinese brush ink painting", "url": ""},
    {"id": "gothic",            "name": "Gothic",               "category": "cultural",     "emoji": "🏰", "color": "#4a148c",
     "description": "Dark medieval Gothic aesthetic", "url": ""},

    # ── Digital ───────────────────────────────────────────────────
    {"id": "cyberpunk",         "name": "Cyberpunk",            "category": "digital",      "emoji": "🌆", "color": "#ff00ff",
     "description": "Neon-lit futuristic cyberpunk city", "url": ""},
    {"id": "steampunk",         "name": "Steampunk",            "category": "digital",      "emoji": "⚙️", "color": "#795548",
     "description": "Victorian steam-powered aesthetic", "url": ""},
    {"id": "futuristic",        "name": "Futuristic",           "category": "digital",      "emoji": "🚀", "color": "#00e5ff",
     "description": "Clean sleek futuristic design", "url": ""},
    {"id": "sci_fi",            "name": "Sci-Fi",               "category": "digital",      "emoji": "🛸", "color": "#18ffff",
     "description": "Science fiction cinematic look", "url": ""},
    {"id": "fantasy",           "name": "Fantasy",              "category": "digital",      "emoji": "🧙", "color": "#7e57c2",
     "description": "Magical fantasy illustration", "url": ""},
    {"id": "dark_fantasy",      "name": "Dark Fantasy",         "category": "digital",      "emoji": "🌑", "color": "#311b92",
     "description": "Dark gritty fantasy aesthetic", "url": ""},
    {"id": "vaporwave",         "name": "Vaporwave",            "category": "digital",      "emoji": "🌴", "color": "#e040fb",
     "description": "Retro 80s pink/blue gradient aesthetic", "url": ""},
    {"id": "synthwave",         "name": "Synthwave",            "category": "digital",      "emoji": "🌃", "color": "#ff4081",
     "description": "Retro-futuristic neon grid aesthetic", "url": ""},
    {"id": "neon_glow",         "name": "Neon Glow",            "category": "digital",      "emoji": "💡", "color": "#76ff03",
     "description": "Vibrant neon light glow effect", "url": ""},
    {"id": "glitch_art",        "name": "Glitch Art",           "category": "digital",      "emoji": "📺", "color": "#ea80fc",
     "description": "Digital glitch distortion effect", "url": ""},
    {"id": "pixel_art",         "name": "Pixel Art",            "category": "digital",      "emoji": "👾", "color": "#69f0ae",
     "description": "8-bit retro pixel game style", "url": ""},
    {"id": "voxel_art",         "name": "Voxel Art",            "category": "digital",      "emoji": "🧊", "color": "#40c4ff",
     "description": "3D voxel block art style", "url": ""},
    {"id": "low_poly",          "name": "Low Poly",             "category": "digital",      "emoji": "🔺", "color": "#69f0ae",
     "description": "Low polygon geometric art", "url": ""},
    {"id": "3d_render",         "name": "3D Render",            "category": "digital",      "emoji": "💎", "color": "#b2dfdb",
     "description": "Photorealistic 3D CGI render", "url": ""},
    {"id": "isometric",         "name": "Isometric",            "category": "digital",      "emoji": "📐", "color": "#80cbc4",
     "description": "Isometric 3D architectural view", "url": ""},

    # ── Photography ───────────────────────────────────────────────
    {"id": "cinematic",         "name": "Cinematic",            "category": "photography",  "emoji": "🎞️", "color": "#8d6e63",
     "description": "Cinematic teal-and-orange grade", "url": ""},
    {"id": "film_grain",        "name": "Film Grain",           "category": "photography",  "emoji": "📽️", "color": "#a1887f",
     "description": "Analog film grain texture", "url": ""},
    {"id": "film_noir",         "name": "Film Noir",            "category": "photography",  "emoji": "🎬", "color": "#757575",
     "description": "High-contrast black and white cinematic", "url": ""},
    {"id": "black_and_white",   "name": "Black & White",        "category": "photography",  "emoji": "⬛", "color": "#757575",
     "description": "Classic monochrome", "url": ""},
    {"id": "sepia_tone",        "name": "Sepia Tone",           "category": "photography",  "emoji": "🟫", "color": "#a0785a",
     "description": "Warm old-photo sepia tone", "url": ""},
    {"id": "vintage",           "name": "Vintage",              "category": "photography",  "emoji": "📷", "color": "#bcaaa4",
     "description": "Aged vintage film look", "url": ""},
    {"id": "retro",             "name": "Retro",                "category": "photography",  "emoji": "🕹️", "color": "#ef9a9a",
     "description": "70s/80s retro color style", "url": ""},
    {"id": "double_exposure",   "name": "Double Exposure",      "category": "photography",  "emoji": "👥", "color": "#b39ddb",
     "description": "Dreamy double exposure blend", "url": ""},
    {"id": "dreamy",            "name": "Dreamy",               "category": "photography",  "emoji": "☁️", "color": "#e1bee7",
     "description": "Soft dreamy blur and glow", "url": ""},
    {"id": "soft_focus",        "name": "Soft Focus",           "category": "photography",  "emoji": "🌫️", "color": "#f3e5f5",
     "description": "Romantic soft focus portrait", "url": ""},
    {"id": "dramatic_lighting", "name": "Dramatic Lighting",    "category": "photography",  "emoji": "🎭", "color": "#37474f",
     "description": "High-contrast dramatic shadows", "url": ""},
    {"id": "golden_hour",       "name": "Golden Hour",          "category": "photography",  "emoji": "🌅", "color": "#ff8f00",
     "description": "Warm sunset golden hour glow", "url": ""},
    {"id": "night_mode",        "name": "Night Mode",           "category": "photography",  "emoji": "🌙", "color": "#1a237e",
     "description": "Cool blue night photography", "url": ""},
    {"id": "studio_lighting",   "name": "Studio Lighting",      "category": "photography",  "emoji": "💡", "color": "#f5f5f5",
     "description": "Professional studio portrait light", "url": ""},
    {"id": "hdr",               "name": "HDR",                  "category": "photography",  "emoji": "🌈", "color": "#00bcd4",
     "description": "High dynamic range vivid look", "url": ""},
]

CATEGORIES = sorted(set(s["category"] for s in STYLES))


def get_all_styles():      return STYLES
def get_styles_by_category(cat): return [s for s in STYLES if s["category"] == cat]
def get_style_by_id(sid):  return next((s for s in STYLES if s["id"] == sid), None)

def get_style_image_path(style_id: str, style_images_dir: str = "style_images") -> Optional[Path]:
    for ext in ["jpg", "jpeg", "png", "webp"]:
        p = Path(style_images_dir) / f"{style_id}.{ext}"
        if p.exists():
            return p
    return None

def _make_gradient_placeholder(style: dict, size: int = 256) -> Image.Image:
    """Create a beautiful gradient placeholder from the style color"""
    hex_color = style.get("color", "#888888").lstrip("#")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)

    arr = np.zeros((size, size, 3), dtype=np.uint8)
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * size)
            arr[y, x, 0] = int(r * (1-t) + min(r+60, 255) * t)
            arr[y, x, 1] = int(g * (1-t) + min(g+40, 255) * t)
            arr[y, x, 2] = int(b * (1-t) + min(b+80, 255) * t)
    return Image.fromarray(arr)

def download_style_image(style: dict, save_dir: str = "style_images") -> Path:
    Path(save_dir).mkdir(parents=True, exist_ok=True)
    save_path = Path(save_dir) / f"{style['id']}.jpg"
    if save_path.exists() and save_path.stat().st_size > 1000:
        return save_path

    url = style.get("url", "")
    if url and _REQUESTS_OK:
        try:
            resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
            if resp.status_code == 200:
                img = Image.open(io.BytesIO(resp.content)).convert("RGB").resize((256,256), Image.LANCZOS)
                img.save(save_path, "JPEG", quality=85)
                return save_path
        except Exception as e:
            pass  # fall through to placeholder

    # Generate gradient placeholder
    img = _make_gradient_placeholder(style)
    img.save(save_path, "JPEG", quality=85)
    return save_path

def initialize_style_library(style_images_dir: str = "style_images"):
    Path(style_images_dir).mkdir(parents=True, exist_ok=True)
    print(f"Initializing {len(STYLES)} styles...")
    for style in STYLES:
        p = get_style_image_path(style["id"], style_images_dir)
        if p is None:
            download_style_image(style, style_images_dir)
    print(f"✅ {len(STYLES)} styles ready!")
