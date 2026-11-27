import concurrent.futures
import logging
import os
import sys
import threading
from datetime import datetime

import spotipy
import yt_dlp
from dotenv import load_dotenv
from spotipy.exceptions import SpotifyException
from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth

# Load environment variables from .env
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class TrackSnatcher:
    def __init__(self):
        self.client_id = os.getenv("SPOTIPY_CLIENT_ID")
        self.client_secret = os.getenv("SPOTIPY_CLIENT_SECRET")
        self.redirect_uri = os.getenv(
            "SPOTIPY_REDIRECT_URI", "http://127.0.0.1:8888/callback"
        )

        if not self.client_id or not self.client_secret:
            logger.error("Missing Spotify credentials in .env file!")
            sys.exit(1)

        if "localhost" in self.redirect_uri:
            logger.warning(
                "SPOTIPY_REDIRECT_URI uses 'localhost', which Spotify deprecated in Nov 2025. "
                "Update .env and your Spotify Dashboard to 'http://127.0.0.1:8888/callback'."
            )

        # Base output directory setup: <cwd>/assets/downloaded_songs/
        self.base_output_dir = os.path.join(os.getcwd(), "assets", "downloaded_songs")
        self.output_dir = self.base_output_dir
        os.makedirs(self.base_output_dir, exist_ok=True)

    def _get_sp_client(self, auth_type="user"):
        """Returns a Spotify client based on required auth flow."""
        if auth_type == "user":
            return spotipy.Spotify(
                auth_manager=SpotifyOAuth(
                    client_id=self.client_id,
                    client_secret=self.client_secret,
                    redirect_uri=self.redirect_uri,
                    scope="user-library-read playlist-read-private playlist-read-collaborative",
                )
            )
        return spotipy.Spotify(
            auth_manager=SpotifyClientCredentials(
                client_id=self.client_id, client_secret=self.client_secret
            )
        )

    def fetch_liked_songs(self):
        """Fetches user's liked songs."""
        sp = self._get_sp_client(auth_type="user")
        logger.info("Fetching Liked Songs...")
        songs = []
        results = sp.current_user_saved_tracks()
        while results:
            for item in results.get("items", []):
                track = item.get("track")
                if not track:
                    continue
                artists = track.get("artists") or []
                artist = artists[0]["name"] if artists else "Unknown"
                songs.append(self._clean_string(f"{track['name']} {artist}"))
            results = sp.next(results) if results.get("next") else None
        return songs

    def fetch_playlist_songs(self, playlist_link):
        """Fetches songs from a Spotify playlist link."""
        sp = self._get_sp_client(auth_type="user")
        try:
            playlist_id = playlist_link.split("playlist/")[1].split("?")[0].strip("/")
        except IndexError:
            logger.error("Invalid Playlist URL.")
            return []

        logger.info(f"Fetching Playlist: {playlist_id}")
        songs = []
        try:
            results = sp.playlist_items(playlist_id, additional_types=("track",))
        except SpotifyException as e:
            if e.http_status == 403:
                logger.error(
                    "Spotify returned 403 Forbidden. Under Spotify's Feb 2026 Dev Mode rules, "
                    "playlist items can only be fetched for playlists you own or collaborate on "
                    "(and the app owner must have Spotify Premium)."
                )
            else:
                logger.error(f"Spotify API error fetching playlist: {e}")
            return []

        while results:
            for item in results.get("items", []):
                # Spotify Feb 2026 Dev Mode renamed 'track' -> 'item'
                track = item.get("item") or item.get("track")
                if not track or track.get("type") not in (None, "track"):
                    continue
                name = track.get("name")
                if not name:
                    continue
                artists = track.get("artists") or []
                artist = artists[0]["name"] if artists else "Unknown"
                songs.append(self._clean_string(f"{name} {artist}"))
            results = sp.next(results) if results.get("next") else None
        return songs

    def _clean_string(self, text):
        """Removes non-ASCII and special characters for filesystem/search safety."""
        # Remove non-ASCII
        ascii_text = "".join([i if ord(i) < 128 else " " for i in text])
        # Keep only alphanumeric and spaces
        return "".join(e for e in ascii_text if e.isalnum() or e.isspace()).strip()

    def search_and_download(self, song_name):
        """Internal helper to find first YouTube result and download as MP3."""
        # Using yt-dlp internal search instead of external search libraries
        search_query = f"ytsearch1:{song_name} Lyrics"

        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(self.output_dir, "%(title)s.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([search_query])
            return True
        except Exception as e:
            logger.error(f"Error downloading {song_name}: {e}")
            return False

    def run_download_process(self, songs, max_threads=5):
        """Orchestrates Pass 1 and Pass 2 retry logic."""
        if not songs:
            logger.warning("No tracks found to download.")
            return

        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
        self.output_dir = os.path.join(
            self.base_output_dir, f"download_{timestamp}"
        )
        os.makedirs(self.output_dir, exist_ok=True)
        logger.info(f"Saving tracks to: {self.output_dir}")

        total = len(songs)
        completed = 0
        failed_pass1 = []
        lock = threading.Lock()

        def worker(song, pass_num):
            nonlocal completed
            if self.search_and_download(song):
                with lock:
                    completed += 1
                    logger.info(
                        f"[Pass {pass_num}] Downloaded ({completed}/{total}): {song}"
                    )
                return None
            return song

        logger.info(f"--- Starting Pass 1 ({total} songs) ---")
        with concurrent.futures.ThreadPoolExecutor(max_threads) as executor:
            futures = [executor.submit(worker, s, 1) for s in songs]
            for f in concurrent.futures.as_completed(futures):
                res = f.result()
                if res:
                    failed_pass1.append(res)

        # Save failed.txt
        failed_path = os.path.join(self.output_dir, "failed.txt")
        if failed_pass1:
            with open(failed_path, "w", encoding="utf-8") as f:
                f.write("\n".join(failed_pass1))

            logger.info(f"--- Starting Pass 2 (Retrying {len(failed_pass1)} songs) ---")
            failed_pass2 = []
            with concurrent.futures.ThreadPoolExecutor(max_threads) as executor:
                futures = [executor.submit(worker, s, 2) for s in failed_pass1]
                for f in concurrent.futures.as_completed(futures):
                    res = f.result()
                    if res:
                        failed_pass2.append(res)

            if failed_pass2:
                with open(
                    os.path.join(self.output_dir, "failed2.txt"), "w", encoding="utf-8"
                ) as f:
                    f.write("\n".join(failed_pass2))
                logger.warning(
                    f"Process complete. {len(failed_pass2)} permanent failures. Check failed2.txt"
                )
            else:
                logger.info("All songs recovered in Pass 2!")
        else:
            logger.info("Perfect run! No failures.")


def main():
    # This is the entry point for the CLI
    from track_snatch.__main__ import main as cli_main

    cli_main()


if __name__ == "__main__":
    main()
