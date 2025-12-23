import concurrent.futures
import logging
import os
import sys
import threading

import spotipy
import yt_dlp
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth

# Load environment variables from .env
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger()


class TrackSnatcher:
    def __init__(self):
        self.client_id = os.getenv("SPOTIPY_CLIENT_ID")
        self.client_secret = os.getenv("SPOTIPY_CLIENT_SECRET")
        self.redirect_uri = os.getenv(
            "SPOTIPY_REDIRECT_URI", "http://localhost:8888/callback"
        )

        if not self.client_id or not self.client_secret:
            logger.error("Missing Spotify credentials in .env file!")
            sys.exit(1)

        # Output directory setup
        # Points to track-snatch/assets/downloaded_songs/
        base_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )
        self.output_dir = os.path.join(base_path, "assets", "downloaded_songs")
        os.makedirs(self.output_dir, exist_ok=True)

    def _get_sp_client(self, auth_type="client"):
        """Returns a Spotify client based on required scope."""
        if auth_type == "user":
            return spotipy.Spotify(
                auth_manager=SpotifyOAuth(
                    client_id=self.client_id,
                    client_secret=self.client_secret,
                    redirect_uri=self.redirect_uri,
                    scope="user-library-read",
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
            for item in results["items"]:
                track = item["track"]
                artist = track["artists"][0]["name"] if track["artists"] else "Unknown"
                songs.append(self._clean_string(f"{track['name']} {artist}"))
            results = sp.next(results) if results["next"] else None
        return songs

    def fetch_playlist_songs(self, playlist_link):
        """Fetches songs from a public playlist link."""
        sp = self._get_sp_client(auth_type="client")
        try:
            playlist_id = playlist_link.split("playlist/")[1].split("?")[0]
        except IndexError:
            logger.error("Invalid Playlist URL.")
            return []

        logger.info(f"Fetching Playlist: {playlist_id}")
        songs = []
        results = sp.playlist_tracks(playlist_id)
        while results:
            for item in results["items"]:
                if item["track"]:
                    track = item["track"]
                    artist = (
                        track["artists"][0]["name"] if track["artists"] else "Unknown"
                    )
                    songs.append(self._clean_string(f"{track['name']} {artist}"))
            results = sp.next(results) if results["next"] else None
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
            "outtmpl": f"{self.output_dir}/%(title)s.%(ext)s",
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
            with open(failed_path, "w") as f:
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
                with open(os.path.join(self.output_dir, "failed2.txt"), "w") as f:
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
