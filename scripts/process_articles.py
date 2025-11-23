"""
Processing script that:
1. Loops through JSON files in data/raw/
2. Extracts important metadata and fields
3. Processes related PDF files and attaches extracted text
4. Outputs all processed articles to a single latest.json file
"""
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

# Fix Windows encoding issues for Arabic text
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.utils.pdf_processor import extract_pdf_text, find_pdf_for_article


def extract_metadata(article: Dict) -> Dict:
    """
    Extracts only the important metadata and fields from an article.
    
    Args:
        article: Raw article dictionary from API
        
    Returns:
        Dictionary with extracted metadata
    """
    metadata = {
        "id": article.get("id"),
        "uuid": article.get("uuid"),
        "type": article.get("type"),
        "title": article.get("title", ""),
        "url": article.get("url", ""),
        "content": article.get("content", ""),
        "summary": article.get("summary", ""),
        "language": article.get("language", "ar"),
        "created": article.get("created", ""),
        "author_name": article.get("author_name", ""),
        "content_type": None,  # Will be determined below
        "pdf_content": None,  # Will be populated if PDF is found
        "pdf_path": None,  # Path to PDF if found
        "processing_timestamp": None  # Will be set when processing
    }
    
    # Determine content type based on URL
    url = metadata.get("url", "").lower()
    if "doha-book" in url or "/book/" in url or "كتاب" in url:
        metadata["content_type"] = "doha_book"
    elif "/article-list/" in url or "/magazine/" in url:
        metadata["content_type"] = "magazine"
    else:
        metadata["content_type"] = "unknown"
    
    return metadata


def process_json_file_to_list(json_file_path: str, pdf_base_dir: Optional[str] = None) -> List[Dict]:
    """
    Processes a single JSON file containing articles and returns list of processed articles.
    
    Args:
        json_file_path: Path to JSON file with articles
        pdf_base_dir: Base directory to search for PDFs
        
    Returns:
        List of processed articles
    """
    print(f"\n{'=' * 80}")
    print(f"Processing file: {json_file_path}")
    print(f"{'=' * 80}")
    
    # Load JSON file
    try:
        with open(json_file_path, "r", encoding="utf-8") as f:
            articles = json.load(f)
    except Exception as e:
        print(f"[!] ERROR: Failed to load JSON file {json_file_path}: {e}")
        return []
    
    if not isinstance(articles, list):
        print(f"[!] ERROR: JSON file does not contain a list of articles")
        return []
    
    print(f"[+] Loaded {len(articles)} articles from {json_file_path}")
    
    processed_count = 0
    pdf_processed_count = 0
    processed_articles = []
    
    # Process each article (with progress updates every 10 articles)
    for idx, article in enumerate(articles, start=1):
        # Extract metadata
        metadata = extract_metadata(article)
        
        # Try to find and process PDF (skip PDF processing on startup for speed)
        # Set PROCESS_PDFS=true to enable PDF extraction
        process_pdfs = os.getenv("PROCESS_PDFS", "false").lower() == "true"
        if process_pdfs:
            pdf_path = find_pdf_for_article(article, pdf_base_dir)
            if pdf_path:
                pdf_text = extract_pdf_text(pdf_path)
                if pdf_text:
                    metadata["pdf_content"] = pdf_text
                    metadata["pdf_path"] = pdf_path
                    pdf_processed_count += 1
            else:
                metadata["pdf_content"] = None
                metadata["pdf_path"] = None
        else:
            metadata["pdf_content"] = None
            metadata["pdf_path"] = None
        
        # Add processing timestamp
        from datetime import datetime
        metadata["processing_timestamp"] = datetime.now().isoformat()
        
        processed_articles.append(metadata)
        processed_count += 1
        
        # Progress update every 10 articles or on last article
        if idx % 10 == 0 or idx == len(articles):
            print(f"  [Progress] Processed {idx}/{len(articles)} articles...")
    
    print(f"\n{'=' * 80}")
    print(f"Processing complete for {json_file_path}")
    print(f"  - Articles processed: {processed_count}/{len(articles)}")
    print(f"  - PDFs processed: {pdf_processed_count}")
    print(f"{'=' * 80}")
    
    return processed_articles


def process_all_json_files(input_dir: str = "data/raw", pdf_base_dir: Optional[str] = None, output_dir: str = "data/cleaned"):
    """
    Loops through all JSON files in the input directory and processes them.
    Collects all processed articles and saves them into a single latest.json file in the output directory.
    
    Args:
        input_dir: Directory containing raw JSON files
        pdf_base_dir: Base directory to search for PDFs
        output_dir: Directory to save cleaned JSON files
    """
    print("=" * 80)
    print("STEP 2: Processing JSON Files")
    print("=" * 80)
    
    if not os.path.exists(input_dir):
        print(f"[!] ERROR: Input directory does not exist: {input_dir}")
        return
    
    # Find all JSON files
    json_files = list(Path(input_dir).glob("*.json"))
    
    if not json_files:
        print(f"[!] No JSON files found in {input_dir}")
        return
    
    print(f"[+] Found {len(json_files)} JSON file(s) to process")
    
    all_cleaned_articles: List[Dict] = []
    total_processed = 0
    
    # Process each JSON file
    for json_file in json_files:
        # process_json_file_to_list now returns a list of processed articles
        processed_articles_from_file = process_json_file_to_list(str(json_file), pdf_base_dir)
        all_cleaned_articles.extend(processed_articles_from_file)
        total_processed += len(processed_articles_from_file)
    
    # Save all cleaned articles to a single latest.json file
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "latest.json")
    
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(all_cleaned_articles, f, ensure_ascii=False, indent=2)
        print(f"\n[+] Saved all {len(all_cleaned_articles)} cleaned articles to {output_path}")
    except Exception as e:
        print(f"[!] ERROR: Failed to save all cleaned articles to {output_path}: {e}")
    
    print("\n" + "=" * 80)
    print("FINAL SUMMARY")
    print("=" * 80)
    print(f"Total JSON files processed: {len(json_files)}")
    print(f"Total articles processed: {total_processed}")
    print(f"Output file: {output_path}")
    print("=" * 80)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Process articles from JSON files")
    parser.add_argument("--input-dir", default="data/raw", help="Input directory with JSON files")
    parser.add_argument("--pdf-dir", default="data/pdfs", help="Directory with PDF files")
    parser.add_argument("--output-dir", default="data/cleaned", help="Output directory for processed files")
    args = parser.parse_args()
    
    process_all_json_files(args.input_dir, args.pdf_dir, args.output_dir)

