"""
PDF processing utility for extracting text from PDF files.
Uses local libraries (PyPDF2) - no external API calls.
"""
import os
from typing import Optional
from pathlib import Path

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("[!] WARNING: PyPDF2 not available. PDF processing will be skipped.")


def extract_pdf_text(pdf_path: str) -> Optional[str]:
    """
    Extracts text from a PDF file using PyPDF2.
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        Extracted text as string, or None if extraction fails
    """
    if not PDF_AVAILABLE:
        print(f"[!] PyPDF2 not available, skipping PDF: {pdf_path}")
        return None
    
    if not os.path.exists(pdf_path):
        print(f"[!] PDF file not found: {pdf_path}")
        return None
    
    try:
        text_content = []
        
        with open(pdf_path, "rb") as pdf_file:
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            # Extract text from each page
            for page_num, page in enumerate(pdf_reader.pages, start=1):
                try:
                    page_text = page.extract_text()
                    if page_text.strip():
                        text_content.append(page_text)
                except Exception as e:
                    print(f"[!] Error extracting text from page {page_num} of {pdf_path}: {e}")
                    continue
        
        extracted_text = "\n\n".join(text_content)
        
        if extracted_text.strip():
            print(f"[+] Successfully extracted {len(extracted_text)} characters from {pdf_path}")
            return extracted_text
        else:
            print(f"[!] No text extracted from {pdf_path}")
            return None
            
    except Exception as e:
        print(f"[!] Error processing PDF {pdf_path}: {e}")
        return None


def find_pdf_for_article(article: dict, pdf_base_dir: Optional[str] = None) -> Optional[str]:
    """
    Attempts to find a PDF file associated with an article.
    
    Looks for PDFs by:
    1. Article ID
    2. Article UUID
    3. Article title (sanitized)
    4. URL-based filename
    
    Args:
        article: Article dictionary with id, uuid, title, url
        pdf_base_dir: Base directory to search for PDFs (optional)
        
    Returns:
        Path to PDF file if found, None otherwise
    """
    if not pdf_base_dir:
        # Default PDF directory
        pdf_base_dir = "data/pdfs"
    
    if not os.path.exists(pdf_base_dir):
        return None
    
    # Try different naming patterns
    article_id = article.get("id", "")
    article_uuid = article.get("uuid", "")
    article_title = article.get("title", "")
    article_url = article.get("url", "")
    
    # Sanitize title for filename
    def sanitize_filename(text: str) -> str:
        # Remove invalid filename characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            text = text.replace(char, "_")
        return text.strip()
    
    # Search patterns
    search_patterns = []
    
    if article_id:
        search_patterns.extend([
            f"{article_id}.pdf",
            f"article_{article_id}.pdf",
            f"id_{article_id}.pdf"
        ])
    
    if article_uuid:
        search_patterns.extend([
            f"{article_uuid}.pdf",
            f"uuid_{article_uuid}.pdf"
        ])
    
    if article_title:
        sanitized_title = sanitize_filename(article_title)
        if sanitized_title:
            search_patterns.extend([
                f"{sanitized_title}.pdf",
                f"{sanitized_title[:50]}.pdf"  # Truncate if too long
            ])
    
    if article_url:
        # Extract filename from URL
        url_parts = article_url.split("/")
        if url_parts:
            last_part = url_parts[-1]
            if last_part:
                search_patterns.append(f"{last_part}.pdf")
    
    # Search for PDF files
    pdf_dir = Path(pdf_base_dir)
    
    for pattern in search_patterns:
        pdf_path = pdf_dir / pattern
        if pdf_path.exists() and pdf_path.is_file():
            return str(pdf_path)
    
    # Also search for any PDF with article ID in filename
    if article_id:
        for pdf_file in pdf_dir.glob("*.pdf"):
            if article_id in pdf_file.stem:
                return str(pdf_file)
    
    return None

