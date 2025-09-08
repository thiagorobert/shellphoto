# ShellPhoto

Display photos in your terminal. Select photos from Google Photos or Drive.

## Features

- **High-quality terminal display** using chafa with rich-pixels fallback
- **Google Photos integration** via Picker API - select and download photos interactively
- **Google Drive integration** - sync photos from your 'content' folder
- **Local photo support** - display random images from local directory
- **Smart caching** - avoid duplicate downloads, build your local collection
- **Command-line flags** for different photo sources

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/shellphoto.git
cd shellphoto
```

2. Install dependencies with uv:
```bash
uv sync
```

3. (Optional) Install chafa for best image quality:
```bash
# Ubuntu/Debian
sudo apt install chafa

# macOS
brew install chafa
```

## Setup

### For Google Photos (Optional)
1. Create a Google Cloud Project
2. Enable the Google Photos Picker API
3. Create OAuth 2.0 credentials
4. Download `credentials.json` to the project directory

### For Google Drive (Optional)
1. Enable the Google Drive API in your GCP project
2. Create a 'content' folder in your Google Drive
3. Add photos to the folder

## Usage

### Local photos only (default)
```bash
uv run main.py
```
Uses photos from the local `content/` directory.

### Google Photos Picker
```bash
uv run main.py --picker
```
- Opens picker interface in your browser
- Select photos from your Google Photos library
- Downloads all selected photos to local `content/` directory
- Displays one randomly

### Google Drive
```bash
uv run main.py --drive
```
- Downloads photos from your Google Drive 'content' folder
- Skips photos that already exist locally
- Displays one randomly

### Combined
```bash
uv run main.py --picker --drive
```
Tries picker first, then Drive, then local fallback.

## File Structure

```
shellphoto/
├── main.py              # Entry point with CLI arguments
├── localstorage.py      # Local photo handling
├── googlepicker.py      # Google Photos Picker API
├── googledrive.py       # Google Drive API
├── generateimage.py     # Image display and processing
├── content/             # Local photo cache/storage
├── credentials.json     # OAuth credentials (you provide)
└── pyproject.toml       # Dependencies and project config
```

## Dependencies

- `rich` - Terminal formatting and display
- `rich-pixels` - Terminal image rendering
- `google-auth` - Google OAuth authentication
- `google-auth-oauthlib` - OAuth flow
- `google-api-python-client` - Google APIs
- `requests` - HTTP requests
- `Pillow` - Image processing

## Use in .bashrc

Add to your `.bashrc` or `.zshrc` for daily photo displays:

```bash
# Show random photo on terminal startup
cd /path/to/shellphoto && uv run main.py
```

## License

MIT License