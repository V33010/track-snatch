# 🎵 TrackSnatch
TrackSnatch is a high-speed, automated tool designed to bridge the gap between your Spotify library and your local storage. It extracts metadata from your Spotify Liked Songs or playlists and sources the highest quality audio matches from YouTube, converting them into organized MP3 files.

## ✨ Features
**Liked Songs Mode**: Authenticate and download your entire personal "Liked" library.

**Playlist Mode**: Provide a link to a Spotify playlist to snatch all tracks.

**Intelligent Retry (Pass 1 & 2)**: Automatically tracks failed downloads and performs a second attempt to ensure maximum completion.

**Clean Metadata**: Sanitizes song titles and artist names in-memory to prevent filesystem errors and improve YouTube search accuracy.

**Multi-threaded**: Uses concurrent processing to search and download multiple songs simultaneously.

**Modern Tooling**: Built with `uv` for fast dependency management and `yt-dlp[default]` for robust audio extraction without external search overhead.

## 🛠️ Prerequisites
Before you start, ensure you have the following installed on your system:

**Python 3.12+**

**FFmpeg**: Essential for converting video streams to MP3.
- **Ubuntu/Debian**: `sudo apt update && sudo apt install ffmpeg`
- **macOS**: `brew install ffmpeg`

**JavaScript Runtime (Required by yt-dlp)**: `yt-dlp` requires an external JS runtime alongside `yt-dlp-ejs` (bundled via `yt-dlp[default]`) to solve YouTube's JS challenges.
- **Deno 2.3.0+ (Recommended, enabled by default in yt-dlp)**: `curl -fsSL https://deno.land/install.sh | sh`
- **Node.js 22+ (Alternative)**: `sudo apt install nodejs` (if using Node instead of Deno, configure `js-runtimes node` in your yt-dlp config).

## 🚀 Installation & Setup
Clone the Repository:
```bash
git clone https://github.com/V33010/track-snatch.git && cd track-snatch
```

Initialize Environment with uv:
```bash
uv lock --upgrade && uv sync
```

Configure Spotify API:

1. Go to the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
2. Create a new App (select **Web API**). Note: Under Spotify's Feb 2026 Development Mode rules, the app owner must have an active **Spotify Premium** subscription.
3. Set the Redirect URI to `http://127.0.0.1:8888/callback` (Spotify no longer allows `http://localhost` redirect URIs).
4. Copy your Client ID and Client Secret.

Set Up Environment Variables:
Create a `.env` file in the root directory:
```bash
cp .env.example .env
```

Open `.env` and paste your credentials:
```env
SPOTIPY_CLIENT_ID='your_client_id_here'
SPOTIPY_CLIENT_SECRET='your_client_secret_here'
SPOTIPY_REDIRECT_URI='http://127.0.0.1:8888/callback'
```

## 📖 Usage
Run the tool using `uv run`:

1. Download your Liked Songs:
The first time you run this, a browser window will open asking you to log in to Spotify and authorize the app.
```bash
uv run track-snatch liked
```

2. Download a Playlist:
Paste the URL of a Spotify playlist (in Development Mode, Spotify restricts playlist item access to playlists you own or collaborate on).
```bash
uv run track-snatch playlist "https://open.spotify.com/playlist/..."
```

*(You can also run `uv run python -m track_snatch ...`.)*

## 📂 File Structure
Downloaded files are organized automatically:

MP3 Files: Saved to `assets/downloaded_songs/download_dd-mm-yyyy_hh-mm-ss/` per download run.

Error Logs: If any songs fail, `failed.txt` (Pass 1) and `failed2.txt` (Pass 2) will be generated in the same run folder for easy tracking.

## 🤝 Contributing
Contributions are welcome! If you encounter bugs or have feature requests, please open an issue or submit a pull request.

## 📜 License
Distributed under the MIT License. See LICENSE for more information.
