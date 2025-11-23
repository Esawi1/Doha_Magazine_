"""
Script to fetch articles from Doha Magazine API and save to JSON files.
Filters for Magazine and doha_book content only.
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.api_client import fetch_all_articles_from_api


def save_api_to_json(output_dir: str = "data/raw"):
    """
    Fetches all articles from API and saves to JSON files.
    Filters for Magazine and doha_book content only.
    
    Args:
        output_dir: Directory to save JSON files
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    print("=" * 80)
    print("STEP 1: Fetching articles from Doha Magazine API...")
    print("=" * 80)
    
    # Fetch articles (already filtered for Magazine and doha_book in api_client)
    articles = fetch_all_articles_from_api()
    
    if not articles:
        print("[!] ERROR: No articles fetched from API")
        return
    
    print(f"\n[+] Successfully fetched {len(articles)} articles (filtered for Magazine and doha_book)")

    # Save all articles to latest.json (main file)
    latest_file = os.path.join(output_dir, "latest.json")
    
    print(f"\n[+] Saving articles to: {latest_file}")
    
    with open(latest_file, "w", encoding="utf-8") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)
    
    print(f"[+] Successfully saved {len(articles)} articles to {latest_file}")
    
    # Optionally save a timestamped backup (can be disabled by setting SAVE_BACKUP=false)
    save_backup = os.getenv("SAVE_BACKUP", "true").lower() == "true"
    backup_file = None
    if save_backup:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(output_dir, f"backup_{timestamp}.json")
        with open(backup_file, "w", encoding="utf-8") as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"[+] Also saved backup: {backup_file}")
    else:
        print(f"[+] Backup files disabled (set SAVE_BACKUP=false to disable)")
    
    # Print summary
    print("\n" + "=" * 80)
    print("SUMMARY:")
    print("=" * 80)
    print(f"Total articles fetched: {len(articles)}")
    
    # Count by type
    doha_book_count = sum(1 for a in articles if "doha-book" in a.get("url", "").lower() or "/book/" in a.get("url", "").lower() or "كتاب" in a.get("url", "").lower())
    magazine_count = sum(1 for a in articles if "/article-list/" in a.get("url", "").lower() or "/magazine/" in a.get("url", "").lower())
    
    print(f"  - Doha Books: {doha_book_count}")
    print(f"  - Magazine: {magazine_count}")
    print(f"\nMain file: {latest_file}")
    if backup_file:
        print(f"Backup file: {backup_file}")
    print("=" * 80)


if __name__ == "__main__":
    save_api_to_json()

