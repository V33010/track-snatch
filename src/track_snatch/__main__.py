import sys

from track_snatch.core import TrackSnatcher


def print_usage():
    print("Usage:")
    print("  python -m track_snatch liked")
    print("  python -m track_snatch playlist <spotify_link>")


def main():
    if len(sys.argv) < 2:
        print_usage()
        return

    command = sys.argv[1].lower()
    snatcher = TrackSnatcher()

    if command == "liked":
        songs = snatcher.fetch_liked_songs()
        snatcher.run_download_process(songs)

    elif command == "playlist":
        if len(sys.argv) < 3:
            print("Error: Missing playlist link.")
            print_usage()
            return
        link = sys.argv[2]
        songs = snatcher.fetch_playlist_songs(link)
        snatcher.run_download_process(songs)

    else:
        print(f"Unknown command: {command}")
        print_usage()


if __name__ == "__main__":
    main()
