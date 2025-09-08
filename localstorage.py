#!/usr/bin/env python3
"""
Handles retrieving random images from the local content directory.
"""

import random
from pathlib import Path

from rich.console import Console


def get_local_image() -> Path:
    """Get a random image from the local content directory."""
    content_dir = Path("content")

    if not content_dir.exists():
        console = Console()
        console.print("[red]Error:[/red] 'content' directory not found!")
        console.print(
            "Please create a 'content' directory and place your images in it."
        )
        raise SystemExit(1)

    # Find all image files
    image_extensions = {
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".webp",
        ".bmp",
        ".tiff",
        ".heic",
        ".heif",
    }
    image_files = []

    for ext in image_extensions:
        image_files.extend(content_dir.glob(f"*{ext}"))
        image_files.extend(content_dir.glob(f"*{ext.upper()}"))

    if not image_files:
        console = Console()
        console.print("[red]No images found in 'content' directory![/red]")
        console.print("Please add some images to the 'content' directory.")
        raise SystemExit(1)

    # Pick a random image
    return random.choice(image_files)
