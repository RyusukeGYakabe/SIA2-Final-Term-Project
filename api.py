import requests

try:
    from config import youtube_api_key
except ImportError:
    youtube_api_key = None

def search_youtube(query, max_results=5):
    
    if not youtube_api_key:
        print("Error: YouTube API Key is missing or not set in config.py")
        return []

    url = "https://www.googleapis.com/youtube/v3/search"
    
    params = {
        'part': 'snippet',
        'q': query,
        'type': 'video',
        'maxResults': max_results,
        'key': youtube_api_key
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        videos = []

        for item in data.get('items', []):
            snippet = item['snippet']
            video_info = {
                'title': snippet['title'],
                'channel': snippet['channelTitle'],
                'description': snippet['description'],
                'video_id': item['id']['videoId'],
                'thumbnail': snippet['thumbnails']['high']['url']
            }
            videos.append(video_info)
            
        return videos

    except requests.exceptions.RequestException as e:
        print(f"API Request failed: {e}")
        return []

# Quick test if you run this file directly
if __name__ == "__main__":
    test_query = "Python GUI Tutorial"
    print(f"Testing YouTube API search for: '{test_query}'...")
    results = search_youtube(test_query, max_results=3)
    
    for i, vid in enumerate(results, 1):
        print(f"\n{i}. {vid['title']}")
        print(f"   Channel: {vid['channel']}")
        print(f"   ID: {vid['video_id']}")