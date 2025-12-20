# 🎵 TrackSnatch
TrackSnatch is a high-speed, automated tool designed to bridge the gap between your Spotify library and your local storage. It extracts metadata from your Spotify Liked Songs or public playlists and sources the highest quality audio matches from YouTube, converting them into organized MP3 files.

## ✨ Features
**Liked Songs Mode**: Authenticate and download your entire personal "Liked" library.

**Playlist Mode**: Provide a public link to any Spotify playlist to snatch all tracks.

**Intelligent Retry (Pass 1 & 2)**: Automatically tracks failed downloads and performs a second attempt to ensure maximum completion.

**Clean Metadata**: Sanitizes song titles and artist names in-memory to prevent filesystem errors and improve YouTube search accuracy.

**Multi-threaded**: Uses concurrent processing to search and download multiple songs simultaneously.

**Optimized for 2025**: Built with uv for lightning-fast dependency management and yt-dlp for robust audio extraction without external search overhead.

## 🛠️ Prerequisites
Before you start, ensure you have the following installed on your system:

**Python 3.12+**

**FFmpeg**: Essential for converting video streams to MP3.

**Ubuntu/Debian**: sudo apt update && sudo apt install ffmpeg

**macOS**: brew install ffmpeg

**Node.js**: (Optional but recommended) Significantly speeds up YouTube signature extraction and improves reliability.

**Ubuntu/Debian**: sudo apt install nodejs

## 🚀 Installation & Setup
Clone the Repository: `git clone https://github.com/V33010/track-snatch.git cd track-snatch`

Initialize Environment with uv: `uv sync`

Configure Spotify API:

Go to the Spotify Developer Dashboard.

Create a new App.

Set the Redirect URI to `http://localhost:8888/callback`.

Copy your Client ID and Client Secret.

Set Up Environment Variables: Create a .env file in the root directory: `cp .env.example .env` 

Open .env and paste your credentials: 
```
SPOTIPY_CLIENT_ID='your_client_id_here' 
SPOTIPY_CLIENT_SECRET='your_client_secret_here' 
SPOTIPY_REDIRECT_URI='http://localhost:8888/callback'
```

## 📖 Usage
Run the tool using the following commands:

1. Download your Liked Songs
The first time you run this, a browser window will open asking you to log in to Spotify and authorize the app. 
`python -m track_snatch liked`

2. Download a Public Playlist
Simply paste the URL of any public Spotify playlist. 

`python -m track_snatch playlist "https://open.spotify.com/playlist/..."`

## 📂 File Structure
Downloaded files are organized automatically:

MP3 Files: Saved to assets/downloaded_songs/.

Error Logs: If any songs fail, failed.txt (Pass 1) and failed2.txt (Pass 2) will be generated in the same folder for easy tracking.

## 🤝 Contributing
Contributions are welcome! If you encounter bugs or have feature requests, please open an issue or submit a pull request.

## 📜 License
Distributed under the MIT License. See LICENSE for more information.
