"""
URL content extraction utility for fetching and extracting text from article URLs.
"""
import requests
import time
from typing import Optional, Dict
from urllib.parse import urljoin, urlparse

try:
    from bs4 import BeautifulSoup
    BEAUTIFULSOUP_AVAILABLE = True
except ImportError:
    BEAUTIFULSOUP_AVAILABLE = False
    print("[!] WARNING: BeautifulSoup4 not available. HTML parsing will be limited.")


def extract_url_content(url: str, timeout: int = 3, max_retries: int = 1) -> Optional[Dict[str, str]]:
    """
    Fetches content from a URL and extracts text from the HTML.
    
    Args:
        url: URL to fetch content from
        timeout: Request timeout in seconds
        max_retries: Maximum number of retry attempts
        
    Returns:
        Dictionary with 'content' (extracted text) and 'raw_html' (original HTML),
        or None if extraction fails
    """
    if not url or not url.startswith(('http://', 'https://')):
        print(f"[!] Invalid URL: {url}")
        return None
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'ar,en-US;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
    }
    
    for attempt in range(max_retries + 1):
        try:
            print(f"  [URL] Fetching content from: {url} (attempt {attempt + 1}/{max_retries + 1})")
            
            response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
            response.raise_for_status()
            
            # Check if response is HTML
            content_type = response.headers.get('Content-Type', '').lower()
            if 'text/html' not in content_type:
                print(f"  [!] URL does not return HTML content (Content-Type: {content_type})")
                return None
            
            html_content = response.text
            
            # Extract text from HTML
            extracted_text = extract_text_from_html(html_content)
            
            if extracted_text and len(extracted_text.strip()) > 50:  # Minimum content length
                print(f"  [+] Successfully extracted {len(extracted_text)} characters from URL")
                return {
                    'content': extracted_text,
                    'raw_html': html_content,
                    'url': url,
                    'status_code': response.status_code
                }
            else:
                print(f"  [!] Extracted text is too short or empty ({len(extracted_text) if extracted_text else 0} characters)")
                return None
                
        except requests.exceptions.Timeout:
            print(f"  [!] Timeout while fetching URL: {url}")
            if attempt < max_retries:
                time.sleep(1)  # Wait before retry
                continue
            return None
            
        except requests.exceptions.RequestException as e:
            print(f"  [!] Error fetching URL {url}: {e}")
            if attempt < max_retries:
                time.sleep(1)  # Wait before retry
                continue
            return None
            
        except Exception as e:
            print(f"  [!] Unexpected error processing URL {url}: {e}")
            return None
    
    return None


def extract_text_from_html(html_content: str) -> str:
    """
    Extracts text content from HTML, removing tags and formatting.
    
    Args:
        html_content: Raw HTML content
        
    Returns:
        Extracted text content
    """
    if not html_content:
        return ""
    
    if BEAUTIFULSOUP_AVAILABLE:
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Get text content
            text = soup.get_text(separator='\n', strip=True)
            
            # Clean up multiple newlines
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            cleaned_text = '\n'.join(lines)
            
            return cleaned_text
            
        except Exception as e:
            print(f"  [!] Error parsing HTML with BeautifulSoup: {e}")
            # Fall back to regex method
            return extract_text_from_html_regex(html_content)
    else:
        # Fall back to regex method if BeautifulSoup is not available
        return extract_text_from_html_regex(html_content)


def extract_text_from_html_regex(html_content: str) -> str:
    """
    Simple regex-based HTML text extraction (fallback method).
    
    Args:
        html_content: Raw HTML content
        
    Returns:
        Extracted text content
    """
    import re
    
    # Remove script and style tags
    html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', html_content)
    
    # Decode HTML entities
    try:
        import html
        text = html.unescape(text)
    except:
        pass
    
    # Clean up whitespace
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\n\s*\n', '\n', text)
    
    return text.strip()

