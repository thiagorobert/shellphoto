#!/usr/bin/env python3
"""
Image generation and display module.

Handles getting random images from various sources and displaying them in terminal.
"""

from pathlib import Path

from PIL import Image, ImageEnhance
from rich.console import Console
from rich_pixels import Pixels


def fit_to_terminal(
    im: Image.Image, cols: int, rows: int, margin_rows: int = 0
) -> tuple[int, int]:
    """Return (new_w, new_h) in *image pixels* to fit terminal size."""
    max_w_px = max(1, cols)
    usable_rows = max(1, rows - max(0, margin_rows))
    max_h_px = max(2, usable_rows * 2)

    # Allow moderate upscaling for better terminal display
    width_scale = max_w_px / im.width
    height_scale = max_h_px / im.height
    scale = min(width_scale, height_scale)

    new_w = max(1, int(im.width * scale))
    new_h = max(2, int(im.height * scale))

    # Ensure even height for half-block rendering and clamp to max_h_px
    if new_h % 2:
        new_h -= 1
    new_h = min(new_h, max_h_px - (max_h_px % 2))

    return new_w, new_h


def display_image(image_path: Path, margin_rows: int = 1) -> None:
    """Display an image in the terminal using chafa for best quality."""
    console = Console()

    try:
        # Try using chafa first for better quality
        import subprocess

        result = subprocess.run(
            [
                "chafa",
                "--size",
                f"{console.size.width}x{console.size.height - margin_rows}",
                "--format",
                "symbols",
                "--symbols",
                "block",
                str(image_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode == 0:
            print(result.stdout)
            return

    except (subprocess.SubprocessError, FileNotFoundError, subprocess.TimeoutExpired):
        # Fallback to rich-pixels if chafa fails
        pass

    # Fallback to rich-pixels
    try:
        with Image.open(image_path) as im:
            # Convert to RGB if needed (handles HEIC, transparency, etc.)
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")

            new_w, new_h = fit_to_terminal(
                im, console.size.width, console.size.height, margin_rows
            )
            # Use highest quality resampling for better results
            im_resized = im.resize((new_w, new_h), Image.Resampling.LANCZOS)

            # Apply slight sharpening for better terminal display
            enhancer = ImageEnhance.Sharpness(im_resized)
            im_sharpened = enhancer.enhance(1.2)  # 20% more sharpness

            pixels = Pixels.from_image(im_sharpened)

        console.print(pixels)

    except Exception as e:
        console.print(f"[red]Failed to display image:[/red] {e}")
        console.print(f"[yellow]Image:[/yellow] {image_path}")
