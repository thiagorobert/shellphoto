#!/usr/bin/env python3
"""
Displays a random image from various sources in the terminal.
"""

import argparse
from pathlib import Path

from rich.console import Console

from generateimage import display_image
from localstorage import get_local_image
from googlepicker import get_google_picker_image
from googledrive import get_google_drive_image


def get_random_image(use_picker: bool = False, use_drive: bool = False) -> Path:
    """Get a random image based on specified options.

    Args:
        use_picker: If True, try Google Photos Picker first
        use_drive: If True, try Google Drive first (after picker if both enabled)

    By default, uses local content only.
    """
    console = Console()
    cache_dir = Path("content")
    cache_dir.mkdir(exist_ok=True)

    # Try Google Photos Picker if requested
    if use_picker:
        try:
            picker_photo_path = get_google_picker_image(cache_dir)
            if picker_photo_path and picker_photo_path.exists():
                return picker_photo_path
        except Exception as e:
            console.print(f"[yellow]Google Photos Picker unavailable:[/yellow] {e}")

    # Try Google Drive if requested
    if use_drive:
        try:
            drive_photo_path = get_google_drive_image(cache_dir)
            if drive_photo_path and drive_photo_path.exists():
                return drive_photo_path
        except Exception as e:
            console.print(f"[yellow]Google Drive unavailable:[/yellow] {e}")

    # Use local content (default behavior)
    return get_local_image()


def main() -> None:
    """Main function to display a random image."""
    parser = argparse.ArgumentParser(
        description="Display a random image in the terminal",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Use local content only (default)
  python main.py --picker           # Try Google Photos Picker, fallback to local
  python main.py --drive            # Try Google Drive, fallback to local  
  python main.py --picker --drive   # Try picker, then drive, then local
        """.strip(),
    )

    parser.add_argument(
        "--picker",
        action="store_true",
        help="Use Google Photos Picker API to select and download photos",
    )

    parser.add_argument(
        "--drive",
        action="store_true",
        help="Use Google Drive 'content' folder for photos",
    )

    args = parser.parse_args()

    try:
        image_path = get_random_image(use_picker=args.picker, use_drive=args.drive)

        # Print the full filepath before displaying
        console = Console()
        console.print(f"[blue]Displaying:[/blue] {image_path.absolute()}")

        display_image(image_path)

    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
