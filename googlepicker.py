#!/usr/bin/env python3
"""
Google Photos Picker API integration module.

Handles OAuth authentication and photo selection using the Google Photos Picker API.
"""

import pickle
import random
import time
from pathlib import Path
from typing import Dict, Any, Optional, List

import requests
from google.auth.transport.requests import Request, AuthorizedSession
from google_auth_oauthlib.flow import InstalledAppFlow
from rich.console import Console


class GooglePhotosPickerAPI:
    """Google Photos Picker API client with OAuth authentication."""

    def __init__(
        self,
        credentials_file: str = "credentials.json",
        token_file: str = "picker_token.pickle",
    ):
        """Initialize the Google Photos Picker API client.

        Args:
            credentials_file: Path to OAuth credentials JSON file
            token_file: Path to store/load access token
        """
        self.credentials_file = Path(credentials_file)
        self.token_file = Path(token_file)
        self.console = Console()

        # Use the picker scope for Photos Picker API
        self.scopes = [
            "https://www.googleapis.com/auth/photospicker.mediaitems.readonly"
        ]

        self._credentials = None

    def authenticate(self) -> bool:
        """Authenticate with Google Photos Picker API.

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

            return True

        except Exception as e:
            self.console.print(f"[red]Picker authentication failed:[/red] {e}")
            return False

    def create_session(self) -> Optional[Dict[str, Any]]:
        """Create a new picking session.

        Returns:
            Session data including sessionId and pickerUri, or None if failed
        """
        if not self._credentials:
            self.console.print(
                "[red]Not authenticated. Call authenticate() first.[/red]"
            )
            return None

        try:
            authed_session = AuthorizedSession(self._credentials)
            response = authed_session.post(
                "https://photospicker.googleapis.com/v1/sessions",
                headers={"content-type": "application/json"},
                json={},  # Empty body for basic session creation
            )

            if response.status_code == 200:
                return response.json()
            else:
                self.console.print(
                    f"[red]Failed to create session:[/red] {response.status_code}"
                )
                self.console.print(f"Response: {response.text}")
                return None

        except Exception as e:
            self.console.print(f"[yellow]Error creating session:[/yellow] {e}")
            return None

    def poll_session(self, session_id: str) -> bool:
        """Poll session until user finishes selecting media items.

        Args:
            session_id: The session ID to poll

        Returns:
            True if user completed selection, False if failed
        """
        try:
            authed_session = AuthorizedSession(self._credentials)

            while True:
                response = authed_session.get(
                    f"https://photospicker.googleapis.com/v1/sessions/{session_id}"
                )

                if response.status_code != 200:
                    self.console.print(
                        f"[red]Failed to poll session:[/red] {response.status_code}"
                    )
                    return False

                session_data = response.json()

                if session_data.get("mediaItemsSet", False):
                    return True

                # Use recommended polling interval
                poll_config = session_data.get("pollingConfig", {})
                poll_interval = poll_config.get("pollInterval", "5s")
                sleep_time = int(poll_interval.replace("s", ""))
                time.sleep(sleep_time)

        except Exception as e:
            self.console.print(f"[yellow]Error polling session:[/yellow] {e}")
            return False

    def get_media_items(self, session_id: str) -> List[Dict[str, Any]]:
        """Retrieve selected media items from session.

        Args:
            session_id: The session ID

        Returns:
            List of media item dictionaries
        """
        try:
            authed_session = AuthorizedSession(self._credentials)
            media_items = []
            next_page_token = None

            while True:
                params = {"sessionId": session_id, "pageSize": 100}
                if next_page_token:
                    params["pageToken"] = next_page_token

                response = authed_session.get(
                    "https://photospicker.googleapis.com/v1/mediaItems", params=params
                )

                if response.status_code != 200:
                    self.console.print(
                        f"[red]Failed to get media items:[/red] {response.status_code}"
                    )
                    break

                response_data = response.json()
                media_items.extend(response_data.get("mediaItems", []))

                next_page_token = response_data.get("nextPageToken")
                if not next_page_token:
                    break

            return media_items

        except Exception as e:
            self.console.print(f"[yellow]Error getting media items:[/yellow] {e}")
            return []

    def delete_session(self, session_id: str) -> bool:
        """Clean up session after use.

        Args:
            session_id: The session ID to delete

        Returns:
            True if deletion successful, False otherwise
        """
        try:
            authed_session = AuthorizedSession(self._credentials)
            response = authed_session.delete(
                f"https://photospicker.googleapis.com/v1/sessions/{session_id}"
            )
            return response.status_code == 200

        except Exception as e:
            self.console.print(f"[yellow]Error deleting session:[/yellow] {e}")
            return False

    def download_photo(self, photo: Dict[str, Any], download_path: Path) -> bool:
        """Download a photo to local storage.

        Args:
            photo: Photo metadata from get_media_items()
            download_path: Where to save the downloaded photo

        Returns:
            True if download successful, False otherwise
        """
        try:
            # Debug: Print the photo structure to understand what fields are available
            self.console.print(f"[cyan]Photo structure:[/cyan] {photo.keys()}")

            # Try to get download URL from mediaFile.baseUrl (Picker API format)
            if "mediaFile" in photo and "baseUrl" in photo["mediaFile"]:
                download_url = photo["mediaFile"]["baseUrl"] + "=d"
            # Fallback: Try direct baseUrl (Library API format)
            elif "baseUrl" in photo:
                download_url = photo["baseUrl"] + "=d"
            else:
                self.console.print(
                    f"[red]No download URL found in photo data:[/red] {photo}"
                )
                return False

            # Download the photo with OAuth authorization header
            headers = {"Authorization": f"Bearer {self._credentials.token}"}
            response = requests.get(download_url, headers=headers, timeout=30)
            response.raise_for_status()

            # Save to file
            download_path.parent.mkdir(parents=True, exist_ok=True)
            with open(download_path, "wb") as f:
                f.write(response.content)

            return True

        except Exception as e:
            self.console.print(f"[yellow]Error downloading photo:[/yellow] {e}")
            return False

    def get_random_photo_path(self, cache_dir: Path) -> Optional[Path]:
        """Get a random photo using the Picker API and download it.

        This method creates a session, presents the picker URI to the user,
        waits for their selection, and downloads a random selected photo.

        Args:
            cache_dir: Directory to cache downloaded photos

        Returns:
            Path to downloaded photo file, or None if failed
        """
        try:
            # Create session
            session = self.create_session()
            if not session:
                return None

            session_id = session["id"]
            picker_uri = session["pickerUri"]

            # Present picker URI to user
            self.console.print("[cyan]Please visit this URL to select photos:[/cyan]")
            self.console.print(f"[blue]{picker_uri}[/blue]")
            self.console.print("[yellow]Waiting for photo selection...[/yellow]")

            # Poll until user finishes selection
            if not self.poll_session(session_id):
                self.delete_session(session_id)
                return None

            # Get selected media items
            media_items = self.get_media_items(session_id)

            if not media_items:
                self.console.print("[yellow]No photos selected[/yellow]")
                self.delete_session(session_id)
                return None

            self.console.print(
                f"[green]Found {len(media_items)} selected photos[/green]"
            )

            # Download all selected photos to content directory
            downloaded_paths = []

            for i, photo in enumerate(media_items):
                # Generate cache filename - try different possible filename fields
                filename = "photo.jpg"  # default
                if "filename" in photo:
                    filename = photo["filename"]
                elif "mediaFile" in photo and "filename" in photo["mediaFile"]:
                    filename = photo["mediaFile"]["filename"]
                elif "id" in photo:
                    filename = f"{photo['id']}.jpg"

                cache_path = cache_dir / f"picker_{filename}"

                # Download each photo
                self.console.print(
                    f"[cyan]Downloading photo {i + 1}/{len(media_items)}...[/cyan]"
                )
                if self.download_photo(photo, cache_path):
                    downloaded_paths.append(cache_path)
                    self.console.print(f"[green]Saved: {cache_path.name}[/green]")
                else:
                    self.console.print(
                        f"[yellow]Failed to download photo {i + 1}[/yellow]"
                    )

            self.delete_session(session_id)

            if downloaded_paths:
                # Pick a random photo from the downloaded ones to display
                random_path = random.choice(downloaded_paths)
                self.console.print(
                    f"[green]Downloaded {len(downloaded_paths)} photos, displaying: {random_path.name}[/green]"
                )
                return random_path
            else:
                self.console.print("[red]Failed to download any photos[/red]")
                return None

        except Exception as e:
            self.console.print(f"[yellow]Error getting random photo:[/yellow] {e}")
            return None


def get_google_picker_image(cache_dir: Path) -> Optional[Path]:
    """Get a random image using Google Photos Picker API.

    Args:
        cache_dir: Directory to cache downloaded photos

    Returns:
        Path to downloaded photo, or None if failed
    """
    api = GooglePhotosPickerAPI()

    # Try to authenticate
    if not api.authenticate():
        return None

    # Get random photo using picker
    return api.get_random_photo_path(cache_dir)
