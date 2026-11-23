import os
from pathlib import Path
from urllib.parse import quote
import requests

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StudentProjectMediaApp/1.0"
JAMENDO_TRACKS_URL = "https://api.jamendo.com/v3.0/tracks/"


def _load_env_file():
    env_path = Path(__file__).resolve().parent / ".env"
    
    if not env_path.exists():
        return

    try:
        for line in env_path.read_text(encoding = "utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, value = stripped.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except Exception as e:
        print(f"Warning: Could not read .env file: {e}")


_load_env_file()


def get_jamendo_client_id() -> str:
    return os.getenv("JAMENDO_CLIENT_ID", "").strip()


def search_internet_archive(query, rows = 10):
    search_url = "https://archive.org/advancedsearch.php"

    params = {
        "q": f"{query} AND mediatype:movies AND (collection:feature_films OR collection:silent_films OR collection:animationandcartoons)",
        "fl[]": "identifier,title,description",
        "rows": rows,
        "output": "json"
    }

    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(search_url, params = params, headers = headers, timeout = 15)
        response.raise_for_status()
        data = response.json()
        docs = data.get("response", {}).get("docs", [])
        results = []

        for doc in docs:
            identifier = doc.get("identifier")
            results.append({
                "media_type": "video",
                "video_id": identifier,
                "title": doc.get("title", "Untitled"),
                "channel": "Internet Archive",
                "thumbnail_url": f"https://archive.org/services/img/{identifier}"
            })

        return results

    except Exception as e:
        print(f"Error searching Internet Archive: {e}")
        return []


def get_direct_video_stream(identifier):
    metadata_url = f"https://archive.org/metadata/{identifier}"
    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(metadata_url, headers = headers, timeout = 15)
        response.raise_for_status()
        data = response.json()
        files = data.get("files", [])

        for file in files:
            file_name = file.get("name", "")
            if file_name.endswith(".mp4"):
                encoded_file_name = quote(file_name)
                direct_url = f"https://archive.org/download/{identifier}/{encoded_file_name}"
                return direct_url

    except Exception as e:
        print(f"Error fetching metadata for {identifier}: {e}")

    return None

def search_jamendo_tracks(query, limit = 10):
    client_id = get_jamendo_client_id()

    if not client_id:
        print("Error: JAMENDO_CLIENT_ID is missing. Add it to your .env file.")
        return []

    cleaned_query = (query or "").strip()

    if not cleaned_query:
        return []

    params = {
        "client_id": client_id,
        "format": "json",
        "limit": limit,
        "search": cleaned_query,
        "audioformat": "mp32"
    }

    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(JAMENDO_TRACKS_URL, params = params, headers = headers, timeout = 15)
        response.raise_for_status()
        data = response.json()
        header_info = data.get("headers", {})

        if header_info.get("code") not in (0, None):
            print(f"Jamendo API error: {header_info.get('error_message', 'Unknown error')}")
            return []

        tracks = data.get("results", [])
        results = []

        for track in tracks:
            stream_url = track.get("audio")

            if not stream_url:
                continue

            track_name = track.get("name", "Untitled Track")
            artist_name = track.get("artist_name", "Unknown Artist")

            results.append({
                "media_type": "music",
                "track_id": track.get("id"),
                "title": f"{track_name} — {artist_name}",
                "track_name": track_name,
                "artist": artist_name,
                "album": track.get("album_name", ""),
                "stream_url": stream_url,
                "thumbnail_url": track.get("image", ""),
                "duration": track.get("duration", 0)
            })

        return results

    except Exception as e:
        print(f"Error searching Jamendo tracks: {e}")
        return []


# Test
if __name__ == "__main__":
    print("Testing Internet Archive API search...")
    ia_items = search_internet_archive("silent film", rows = 2)
    
    for item in ia_items:
        print(f"\n[Video] Title: {item['title']}")
        print(f"Identifier: {item['video_id']}")
        print(f"Direct Stream URL: {get_direct_video_stream(item['video_id'])}")

    print("\nTesting Jamendo API search...")
    music_items = search_jamendo_tracks("ambient", limit = 3)
    
    for track in music_items:
        print(f"\n[Music] Title: {track['title']}")
        print(f"Album: {track['album']}")
        print(f"Stream URL: {track['stream_url']}")