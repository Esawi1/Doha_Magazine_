"""
Orchestrates the entire batch processing pipeline:
1. Fetch from API and save to JSON
2. Process articles (extract metadata, process PDFs)
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.save_api_to_json import save_api_to_json
from scripts.process_articles import process_all_json_files


def main():
    """Run the complete batch processing pipeline"""
    print("=" * 80)
    print("BATCH PROCESSING PIPELINE")
    print("=" * 80)
    print()
    
    # Step 1: Fetch from API and save to JSON
    print("[STEP 1/2] Fetching from API and saving to JSON...")
    print("-" * 80)
    save_api_to_json()
    print()
    
    # Step 2: Process articles
    print("[STEP 2/2] Processing articles (metadata + PDFs)...")
    print("-" * 80)
    print("Note: PDF processing is disabled by default (set PROCESS_PDFS=true to enable)")
    process_all_json_files()
    print()
    
    print("=" * 80)
    print("BATCH PROCESSING COMPLETE!")
    print("=" * 80)


if __name__ == "__main__":
    main()

