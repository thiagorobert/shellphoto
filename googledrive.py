#!/usr/bin/env python3
"""
Google Drive API integration module.

Handles OAuth authentication and photo retrieval from a Google Drive folder named 'content'.
"""

import pickle
import random
from pathlib import Path
from typing import List, Dict, Any, Optional

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from rich.console import Console


class GoogleDriveAPI:
    """Google Drive API client with OAuth authentication."""

    def __init__(
        self,
        credentials_file: str = "credentials.json",
        token_file: str = "drive_token.pickle",
    ):
        """Initialize the Google Drive API client.

        Args:
            credentials_file: Path to OAuth credentials JSON file
            token_file: Path to store/load access token
        """
        self.credentials_file = Path(credentials_file)
        self.token_file = Path(token_file)
        self.console = Console()

        # Use readonly scope for Google Drive
        self.scopes = ["https://www.googleapis.com/auth/drive.readonly"]

        self._credentials = None
        self._service = None

    def authenticate(self) -> bool:
        """Authenticate with Google Drive API.

        Returns:
            True if authentication successful, False otherwise
        """
        try:
            # Load existing token
            if self.token_file.exists():
                with open(self.token_file, "rb") as token:
                    self._credentials = pickle.load(token)

            # Check if we need to refresh or get new credentials
            if not self._credentials or not self._credentials.valid:
                if (
                    self._credentials
                    and self._credentials.expired
                    and self._credentials.refresh_token
                ):
                    # Refresh existing credentials
                    self._credentials.refresh(Request())
                else:
                    # Get new credentials
                    if not self.credentials_file.exists():
                        self.console.print(
                            "[red]Error:[/red] credentials.json not found!"
                        )
                        self.console.print(
                            "Please download OAuth2 credentials from Google Cloud Console."
                        )
                        return False

                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(self.credentials_file), self.scopes
                    )
                    self._credentials = flow.run_local_server(port=0)

                # Save credentials for next run
                with open(self.token_file, "wb") as token:
                    pickle.dump(self._credentials, token)

            # Build the service
            self._service = build("drive", "v3", credentials=self._credentials)
            return True

        except Exception as e:
            self.console.print(f"[red]Drive authentication failed:[/red] {e}")
            return False

    def find_content_folder(self) -> Optional[str]:
        """Find the 'content' folder in Google Drive.

        Returns:
            Folder ID if found, None otherwise
        """
        try:
            results = (
                self._service.files()
                .list(
                    q="name='content' and mimeType='application/vnd.google-apps.folder'",
                    fields="files(id, name)",
                )
                .execute()
            )

            folders = results.get("files", [])
            if folders:
                return folders[0]["id"]
            else:
                self.console.print(
                    "[yellow]No 'content' folder found in Google Drive[/yellow]"
                )
                return None

        except Exception as e:
            self.console.print(f"[yellow]Error finding content folder:[/yellow] {e}")
            return None

    def get_images_from_folder(self, folder_id: str) -> List[Dict[str, Any]]:
        """Get image files from a Google Drive folder.

        Args:
            folder_id: The Google Drive folder ID

        Returns:
            List of image file metadata dictionaries
        """
        try:
            # Query for image files in the folder
            image_mimes = [
                "image/jpeg",
                "image/jpg",
                "image/png",
                "image/gif",
                "image/webp",
                "image/bmp",
                "image/tiff",
            ]

            mime_query = " or ".join([f"mimeType='{mime}'" for mime in image_mimes])
            query = f"'{folder_id}' in parents and ({mime_query})"

            results = (
                self._service.files()
                .list(q=query, fields="files(id, name, mimeType, size, webContentLink)")
                .execute()
            )

            files = results.get("files", [])
            return files

        except Exception as e:
            self.console.print(
                f"[yellow]Error getting images from folder:[/yellow] {e}"
            )
            return []

    def download_file(self, file_id: str, file_name: str, download_path: Path) -> bool:
        """Download a file from Google Drive.

        Args:
            file_id: Google Drive file ID
            file_name: Name of the file
            download_path: Where to save the downloaded file

        Returns:
            True if download successful, False otherwise
        """
        try:
            # Get file content
            request = self._service.files().get_media(fileId=file_id)

            # Download the file
            import io
            from googleapiclient.http import MediaIoBaseDownload

            fh = io.BytesIO()
            downloader = MediaIoBaseDownload(fh, request)

            done = False
            while done is False:
                status, done = downloader.next_chunk()

            # Save to file
            download_path.parent.mkdir(parents=True, exist_ok=True)
            with open(download_path, "wb") as f:
                f.write(fh.getvalue())

            return True

        except Exception as e:
            self.console.print(f"[yellow]Error downloading file:[/yellow] {e}")
            return False

    def get_random_image_path(self, cache_dir: Path) -> Optional[Path]:
        """Get a random image from Google Drive 'content' folder and download it.

        Args:
            cache_dir: Directory to cache downloaded images

        Returns:
            Path to downloaded image file, or None if failed
        """
        try:
            # Find the content folder
            folder_id = self.find_content_folder()
            if not folder_id:
                return None

            # Get images from the folder
            images = self.get_images_from_folder(folder_id)

            if not images:
                self.console.print(
                    "[yellow]No images found in 'content' folder[/yellow]"
                )
                return None

            self.console.print(
                f"[green]Found {len(images)} images in Google Drive 'content' folder[/green]"
            )

            # Download all images to content directory (skip if already exists)
            downloaded_paths = []
            skipped_count = 0

            for i, image in enumerate(images):
                filename = image.get("name", "image.jpg")

                # Check if file already exists locally (by original filename)
                existing_files = list(cache_dir.glob(f"*_{filename}"))

                if existing_files:
                    # File already exists, add to downloaded_paths and skip download
                    downloaded_paths.append(existing_files[0])
                    skipped_count += 1
                    self.console.print(
                        f"[yellow]Skipping {filename} (already exists locally)[/yellow]"
                    )
                    continue

                # Generate cache filename for new download
                cache_path = cache_dir / f"gdrive_{filename}"

                # Download the image
                self.console.print(
                    f"[cyan]Downloading image {i + 1}/{len(images)}: {filename}[/cyan]"
                )
                if self.download_file(image["id"], filename, cache_path):
                    downloaded_paths.append(cache_path)
                    self.console.print(f"[green]Saved: {cache_path.name}[/green]")
                else:
                    self.console.print(
                        f"[yellow]Failed to download image {i + 1}[/yellow]"
                    )

            if skipped_count > 0:
                self.console.print(
                    f"[blue]Skipped {skipped_count} files (already existed locally)[/blue]"
                )

            if downloaded_paths:
                # Pick a random image from the downloaded ones to display
                random_path = random.choice(downloaded_paths)
                self.console.print(
                    f"[green]Downloaded {len(downloaded_paths)} images, displaying: {random_path.name}[/green]"
                )
                return random_path
            else:
                self.console.print("[red]Failed to download any images[/red]")
                return None

        except Exception as e:
            self.console.print(
                f"[yellow]Error getting random image from Drive:[/yellow] {e}"
            )
            return None


def get_google_drive_image(cache_dir: Path) -> Optional[Path]:
    """Get a random image from Google Drive 'content' folder.

    Args:
        cache_dir: Directory to cache downloaded images

    Returns:
        Path to downloaded image, or None if failed
    """
    api = GoogleDriveAPI()

    # Try to authenticate
    if not api.authenticate():
        return None

    # Get random image
    return api.get_random_image_path(cache_dir)
