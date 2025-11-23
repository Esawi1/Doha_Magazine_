"""API client for Doha Magazine content API"""
import base64
import requests
import time
import json
import os
from typing import List, Dict, Optional
from functools import lru_cache
from pathlib import Path
from app.deps import get_settings


def _get_auth_headers() -> Dict[str, str]:
    """Generates Basic Auth headers for the Doha Magazine API."""
    settings = get_settings()
    credentials = f"{settings.DOHA_API_USERNAME}:{settings.DOHA_API_PASSWORD}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    return {
        "Authorization": f"Basic {encoded_credentials}",
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

 
def fetch_all_articles_from_api() -> List[Dict]:
    """
    Fetches all articles from the Doha Magazine API, handling pagination.
    Filters by content_type=article and language=ar.
    """
    settings = get_settings()
    all_articles: List[Dict] = []
    page = 1
    limit = 100  # Fetch 100 items per page
    
    headers = _get_auth_headers()
    
    print("[API_CLIENT] Starting to fetch articles from Doha Magazine API...")
    
    while True:
        params = {
            "page": page,
            "limit": limit,
            "content_type": "article",
            "language": "ar"
        }
        
        try:
            response = requests.get(
                settings.DOHA_API_ENDPOINT,
                headers=headers,
                params=params,
                timeout=settings.DOHA_API_TIMEOUT
            )
            response.raise_for_status()  # Raise an exception for HTTP errors
            
            data = response.json()
            
            if not data.get("success"):
                print(f"[API_CLIENT] API returned success=false: {data.get('message', 'No message')}")
                break
            
            content_items = data.get("data", {}).get("content", [])
            pagination = data.get("data", {}).get("pagination", {})
            
            if not content_items:
                print("[API_CLIENT] No more content items found or empty response.")
                break
            
            for item in content_items:
                # Filter: Only include doha_book and magazine content
                # Check URL path to determine if it's doha_book or magazine
                url = item.get("url", "").lower()
                path = url.split("/")[-2:] if "/" in url else []  # Get last 2 path segments
                path_str = "/".join(path).lower()
                
                # Include if URL contains doha-book/book pattern or article-list/magazine pattern
                is_doha_book = "doha-book" in url or "/book/" in url or "كتاب" in url
                is_magazine = "/article-list/" in url or "/magazine/" in url
                
                if not (is_doha_book or is_magazine):
                    continue  # Skip items that are not doha_book or magazine
                
                # Extract relevant fields and format
                title = item.get("title", "")
                url = item.get("url", "")
                
                # Prioritize 'processed' body, then 'value'
                body_field = item.get("fields", {}).get("body", {}).get("values", [{}])[0]
                content = body_field.get("processed", body_field.get("value", ""))
                
                # Clean up HTML tags from content if present
                if "<p>" in content or "<div>" in content:
                    try:
                        from bs4 import BeautifulSoup
                        soup = BeautifulSoup(content, 'html.parser')
                        content = soup.get_text(separator=' ', strip=True)
                    except ImportError:
                        # If BeautifulSoup is not available, use simple regex
                        import re
                        content = re.sub(r'<[^>]+>', '', content)
                
                # Extract summary if available
                summary = body_field.get("summary", "")
                if not summary and len(content) > 150:
                    summary = content[:150] + "..."  # Simple summary if none provided
                
                all_articles.append({
                    "id": item.get("id"),
                    "uuid": item.get("uuid"),
                    "type": item.get("type"),
                    "title": title,
                    "url": url,
                    "content": content,
                    "summary": summary,
                    "language": item.get("language"),
                    "created": item.get("created"),
                    "author_name": item.get("author", {}).get("name", "")
                })
            
            print(f"[API_CLIENT] Fetched page {page} with {len(content_items)} items. Total fetched: {len(all_articles)}")
            
            if not pagination.get("has_next_page"):
                print("[API_CLIENT] No more pages to fetch.")
                break
            
            page += 1
            time.sleep(0.1)  # Be polite to the API
            
        except requests.exceptions.RequestException as e:
            print(f"[API_CLIENT] Error fetching articles from API (page {page}): {e}")
            break
        except Exception as e:
            print(f"[API_CLIENT] Unexpected error processing API response (page {page}): {e}")
            break
    
    print(f"[API_CLIENT] Finished fetching. Total unique articles: {len(all_articles)}")
    return all_articles


def load_articles_from_json(json_path: str) -> List[Dict]:
    """
    Load articles from a JSON file.
    
    Args:
        json_path: Path to JSON file (can be a single file or directory)
        
    Returns:
        List of articles
    """
    articles: List[Dict] = []
    
    # If it's a directory, look for latest.json or all JSON files
    if os.path.isdir(json_path):
        # Try latest.json first
        latest_file = os.path.join(json_path, "latest.json")
        if os.path.exists(latest_file):
            json_path = latest_file
        else:
            # Find all JSON files in directory
            json_files = list(Path(json_path).glob("*.json"))
            if json_files:
                # Use the most recent file
                json_path = str(max(json_files, key=os.path.getmtime))
            else:
                print(f"[!] No JSON files found in directory: {json_path}")
                return []
    
    if not os.path.exists(json_path):
        print(f"[!] JSON file not found: {json_path}")
        return []
    
    try:
        print(f"[API_CLIENT] Loading articles from JSON file: {json_path}")
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        # Handle both array of articles and single article object
        if isinstance(data, list):
            articles = data
        elif isinstance(data, dict):
            # If it's a single article, wrap it in a list
            if "id" in data or "title" in data:
                articles = [data]
            # If it's a directory with multiple files, we need to load all
            else:
                articles = []
        
        print(f"[API_CLIENT] Loaded {len(articles)} articles from {json_path}")
        return articles
        
    except Exception as e:
        print(f"[!] Error loading JSON file {json_path}: {e}")
        import traceback
        traceback.print_exc()
        return []


def load_articles_from_processed_dir(processed_dir: str = "data/cleaned") -> List[Dict]:
    """
    Load all articles from processed JSON files.
    Supports both single latest.json file (preferred) and individual files (legacy).
    
    Args:
        processed_dir: Directory containing processed JSON files
        
    Returns:
        List of all articles
    """
    articles: List[Dict] = []
    
    if not os.path.exists(processed_dir):
        print(f"[!] Processed directory not found: {processed_dir}")
        return []
    
    # Priority 1: Try latest.json (single file with all articles)
    latest_file = os.path.join(processed_dir, "latest.json")
    if os.path.exists(latest_file):
        try:
            print(f"[API_CLIENT] Loading articles from latest.json in {processed_dir}")
            with open(latest_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    articles = data
                elif isinstance(data, dict):
                    # Single article object, wrap in list
                    articles = [data]
                print(f"[API_CLIENT] Loaded {len(articles)} articles from latest.json")
                return articles
        except Exception as e:
            print(f"[!] Error loading latest.json: {e}")
    
    # Priority 2: Fallback to individual files (legacy support)
    json_files = list(Path(processed_dir).glob("*.json"))
    
    if not json_files:
        print(f"[!] No JSON files found in: {processed_dir}")
        return []
    
    print(f"[API_CLIENT] Loading articles from {len(json_files)} individual files in {processed_dir}")
    
    for json_file in json_files:
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                article = json.load(f)
                articles.append(article)
        except Exception as e:
            print(f"[!] Error loading {json_file}: {e}")
            continue
    
    print(f"[API_CLIENT] Loaded {len(articles)} articles from processed directory")
    return articles


def get_cached_articles() -> List[Dict]:
    """
    Load articles from JSON files instead of API.
    Tries processed directory first, then input directory.
    No longer uses in-memory cache or API calls.
    """
    settings = get_settings()
    
    # Priority 1: Try processed directory (processed articles with PDF and URL content)
    processed_dir = "data/cleaned"
    if os.path.exists(processed_dir):
        articles = load_articles_from_processed_dir(processed_dir)
        if articles:
            print(f"[API_CLIENT] Using {len(articles)} articles from processed directory")
            return articles
    
    # Priority 2: Try input directory (latest.json or most recent file)
    input_dir = "data/raw"
    if os.path.exists(input_dir):
        articles = load_articles_from_json(input_dir)
        if articles:
            print(f"[API_CLIENT] Using {len(articles)} articles from input directory")
            return articles
    
    # Fallback: If no JSON files found, return empty list
    print("[!] WARNING: No JSON files found in data/cleaned/ or data/raw/")
    print("[!] Please ensure latest.json exists in one of these directories")
    return []

