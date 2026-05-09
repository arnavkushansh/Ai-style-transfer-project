"""
AI Style Transfer - Core ML Model
Uses Adaptive Instance Normalization (AdaIN) with VGG19 encoder
CPU-optimized for Intel UHD Graphics (no GPU required)
"""

import torch
import torch.nn as nn
from torchvision import models
from typing import Tuple


# ─────────────────────────────────────────────
# VGG19 Encoder — extracts style & content features
# ─────────────────────────────────────────────
class VGGEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        # Load pretrained VGG19 (downloads ~550MB first time)
        vgg = models.vgg19(weights=None).features

        # Split into 4 stages (each stage = one relu output)
        self.stage1 = nn.Sequential(*list(vgg.children())[:4])   # relu1_1
        self.stage2 = nn.Sequential(*list(vgg.children())[4:9])  # relu2_1
        self.stage3 = nn.Sequential(*list(vgg.children())[9:18]) # relu3_1
        self.stage4 = nn.Sequential(*list(vgg.children())[18:27])# relu4_1

        # Freeze — we don't train the encoder
        for param in self.parameters():
            param.requires_grad = False

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, ...]:
        h1 = self.stage1(x)
        h2 = self.stage2(h1)
        h3 = self.stage3(h2)
        h4 = self.stage4(h3)
        return h1, h2, h3, h4


# ─────────────────────────────────────────────
# AdaIN — the math that swaps the style
# ─────────────────────────────────────────────
def adaptive_instance_normalization(content_feat: torch.Tensor,
                                     style_feat: torch.Tensor) -> torch.Tensor:
    """
    Normalizes content features using style feature statistics.
    This is the core of the style transfer algorithm.

    Formula: AdaIN(x, y) = σ(y) * ((x - μ(x)) / σ(x)) + μ(y)
    where μ = mean, σ = std, x = content, y = style
    """
    assert content_feat.size()[:2] == style_feat.size()[:2], \
        "Content and style must have same batch size and channels"

    size = content_feat.size()
    B, C = size[0], size[1]

    # Compute per-channel statistics
    content_mean = content_feat.view(B, C, -1).mean(dim=2).view(B, C, 1, 1)
    content_std  = content_feat.view(B, C, -1).std(dim=2).view(B, C, 1, 1) + 1e-5
    style_mean   = style_feat.view(B, C, -1).mean(dim=2).view(B, C, 1, 1)
    style_std    = style_feat.view(B, C, -1).std(dim=2).view(B, C, 1, 1) + 1e-5

    # Normalize content then rescale with style statistics
    normalized = (content_feat - content_mean) / content_std
    return normalized * style_std + style_mean


# ─────────────────────────────────────────────
# Decoder — reconstructs image from styled features
# ─────────────────────────────────────────────
class Decoder(nn.Module):
    """
    Official AdaIN Decoder Architecture
    Compatible with pretrained decoder.pth
    """

    def __init__(self):
        super().__init__()

        self.net = nn.Sequential(

            nn.ReflectionPad2d(1),
            nn.Conv2d(512, 256, 3),
            nn.ReLU(),

            nn.Upsample(scale_factor=2, mode='nearest'),

            nn.ReflectionPad2d(1),
            nn.Conv2d(256, 256, 3),
            nn.ReLU(),

            nn.ReflectionPad2d(1),
            nn.Conv2d(256, 256, 3),
            nn.ReLU(),

            nn.ReflectionPad2d(1),
            nn.Conv2d(256, 256, 3),
            nn.ReLU(),

            nn.ReflectionPad2d(1),
            nn.Conv2d(256, 128, 3),
            nn.ReLU(),

            nn.Upsample(scale_factor=2, mode='nearest'),

            nn.ReflectionPad2d(1),
            nn.Conv2d(128, 128, 3),
            nn.ReLU(),

            nn.ReflectionPad2d(1),
            nn.Conv2d(128, 64, 3),
            nn.ReLU(),

            nn.Upsample(scale_factor=2, mode='nearest'),

            nn.ReflectionPad2d(1),
            nn.Conv2d(64, 64, 3),
            nn.ReLU(),

            nn.ReflectionPad2d(1),
            nn.Conv2d(64, 3, 3),
        )

    def forward(self, x):
        return self.net(x)


# ─────────────────────────────────────────────
# Full Style Transfer Network
# ─────────────────────────────────────────────
class StyleTransferNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = VGGEncoder()
        self.decoder = Decoder()

    def encode(self, x: torch.Tensor) -> Tuple[torch.Tensor, ...]:
        return self.encoder(x)

    def forward(self, content: torch.Tensor,
                style: torch.Tensor,
                alpha: float = 1.0) -> torch.Tensor:
        """
        Args:
            content: content image tensor [B, 3, H, W]
            style:   style image tensor   [B, 3, H, W]
            alpha:   style strength 0.0 (no style) → 1.0 (full style)
        Returns:
            Stylized image tensor [B, 3, H, W]
        """
        # Extract deepest features (relu4_1) for style transfer
        content_feat = self.encoder(content)[-1]
        style_feat   = self.encoder(style)[-1]

        # Apply AdaIN — blend style statistics into content
        stylized_feat = adaptive_instance_normalization(content_feat, style_feat)

        # Alpha blending: mix original content with stylized version
        mixed_feat = alpha * stylized_feat + (1.0 - alpha) * content_feat

        # Decode back to image
        return self.decoder(mixed_feat)

    def load_decoder_weights(self, path: str, device: torch.device):
        """Load pretrained decoder weights"""

        state_dict = torch.load(path, map_location=device)

        # Case 1: checkpoint contains decoder.xxx keys
        if any(k.startswith('decoder.') for k in state_dict.keys()):
            decoder_state = {
                k.replace('decoder.', ''): v
                for k, v in state_dict.items()
                if k.startswith('decoder.')
            }

        # Case 2: checkpoint contains plain numeric keys like 1.weight
        elif any(k.startswith('1.') for k in state_dict.keys()):
            decoder_state = {
                f"net.{k}": v
                for k, v in state_dict.items()
            }

        # Case 3: already correct format
        else:
            decoder_state = state_dict

        self.decoder.load_state_dict(decoder_state, strict=False)

        print(f"✅ Loaded decoder weights from {path}")