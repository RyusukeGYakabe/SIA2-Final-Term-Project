import requests
from urllib.parse import quote

def search_internet_archive(query, rows=10):
    """
    Search the Internet Archive Advanced Search API for reliable video items.
    Filtered by established public domain collections to avoid restricted links.
    """
    search_url = "https://archive.org/advancedsearch.php"
    
    # Filter strictly for stable collections like feature films, silent films, and cartoons
    params = {
        "q": f"{query} AND mediatype:movies AND (collection:feature_films OR collection:silent_films OR collection:animationandcartoons)",
        "fl[]": "identifier,title,description",
        "rows": rows,
        "output": "json"
    }
    
    # Use a standard browser user-agent string to avoid server rejections
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StudentProjectMediaApp/1.0"
    }
    
    try:
        response = requests.get(search_url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        docs = data.get("response", {}).get("docs", [])
        results = []
        
        for doc in docs:
            results.append({
                "identifier": doc.get("identifier"),
                "title": doc.get("title", "Untitled"),
                "description": doc.get("description", "No description available.")
            })
            
        return results
    except Exception as e:
        print(f"Error searching Internet Archive: {e}")
        return []

def get_direct_video_stream(identifier):
    """
    Query the Metadata API using the item identifier 
    to find a stable, playable .mp4 file with URL-encoded paths.
    """
    metadata_url = f"https://archive.org/metadata/{identifier}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StudentProjectMediaApp/1.0"
    }
    
    try:
        response = requests.get(metadata_url, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        files = data.get("files", [])
        
        # Look through the file list to find a file ending in .mp4
        for file in files:
            file_name = file.get("name", "")
            if file_name.endswith(".mp4"):
                # URL-encode the filename so spaces become %20 and special characters are safe
                encoded_file_name = quote(file_name)
                direct_url = f"https://archive.org/download/{identifier}/{encoded_file_name}"
                return direct_url
                
    except Exception as e:
        print(f"Error fetching metadata for {identifier}: {e}")
        
    return None

# --- Quick Test Block ---
if __name__ == "__main__":
    print("Testing Internet Archive API search...")
    query = "silent film"
    items = search_internet_archive(query, rows=3)
    
    for item in items:
        print(f"\nTitle: {item['title']}")
        print(f"Identifier: {item['identifier']}")
        
        stream_url = get_direct_video_stream(item['identifier'])
        print(f"Direct Stream URL: {stream_url}")