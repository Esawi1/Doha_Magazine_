"""Retrieval service for hybrid search"""
from typing import Any, List, Dict, Optional
import numpy as np
from app.deps import get_settings
from app.services.embeddings import generate_embedding
from app.services.api_client import get_cached_articles

# Cache for article embeddings
_article_embeddings_cache: Dict[str, List[float]] = {}  # type: ignore


def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """Calculate cosine similarity between two vectors"""
    try:
        v1 = np.array(vec1)
        v2 = np.array(vec2)
        dot_product = np.dot(v1, v2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(dot_product / (norm1 * norm2))
    except Exception:
        return 0.0


def _get_article_embedding(article: Dict) -> List[float]:
    """Get or generate embedding for an article"""
    article_id = article.get("id", "") or article.get("uuid", "")
    
    # Check cache first
    if article_id in _article_embeddings_cache:
        return _article_embeddings_cache[article_id]
    
    # Generate embedding from article content
    # Combine all available content sources for better semantic matching
    title = article.get('title', '')
    content = article.get('content', '')
    pdf_content = article.get('pdf_content', '')
    url_content = article.get('url_content', '')
    
    # Combine all content sources
    text_to_embed = f"{title} {content}"
    if pdf_content:
        text_to_embed += f" {pdf_content}"
    if url_content:
        text_to_embed += f" {url_content}"
    
    # Limit text length to avoid token limits (roughly 8000 tokens max)
    if len(text_to_embed) > 6000:
        text_to_embed = text_to_embed[:6000]
    
    embedding = generate_embedding(text_to_embed)
    
    # Cache the embedding
    _article_embeddings_cache[article_id] = embedding
    
    return embedding


def hybrid_search(query: str, top_k: int = 8, min_score: Optional[float] = None) -> List[Dict]:
    """
    Perform semantic search on Doha Magazine API articles.
    
    Args:
        query: User query text
        top_k: Number of results to return
        min_score: Minimum score threshold (optional)
    
    Returns:
        List of search result dicts with same format as before
    """
    settings = get_settings()
    
    # Load articles from JSON files (data/cleaned/ or data/raw/)
    try:
        # Get all articles from JSON files (no API calls, no RAM caching)
        articles = get_cached_articles()
        
        if not articles:
            print("[!] No articles available from JSON files")
            print("[!] Please ensure latest.json exists in data/cleaned/ or data/raw/")
            return []
        
        # Generate query embedding
        query_embedding = generate_embedding(query)
        
        # Calculate similarity scores for all articles
        scored_articles = []
        for article in articles:
            # Get article embedding
            article_embedding = _get_article_embedding(article)
            
            # Calculate cosine similarity
            similarity = _cosine_similarity(query_embedding, article_embedding)
            
            # Also do simple keyword matching for hybrid approach
            query_lower = query.lower()
            title_lower = article.get("title", "").lower()
            content_lower = article.get("content", "").lower()
            pdf_content_lower = article.get("pdf_content", "").lower()
            url_content_lower = article.get("url_content", "").lower()
            
            # Combine all content for keyword matching
            all_content_lower = f"{content_lower} {pdf_content_lower} {url_content_lower}"
            
            keyword_score = 0.0
            query_words = query_lower.split()
            title_matches = sum(1 for word in query_words if word in title_lower)
            content_matches = sum(1 for word in query_words if word in all_content_lower)
            
            # Boost score if keywords match in title (more important)
            if title_matches > 0:
                keyword_score += 0.2 * (title_matches / len(query_words))
            if content_matches > 0:
                keyword_score += 0.1 * min(content_matches / len(query_words), 1.0)
            
            # Combine semantic and keyword scores (70% semantic, 30% keyword)
            combined_score = (similarity * 0.7) + (keyword_score * 0.3)
            
            scored_articles.append({
                "article": article,
                "score": combined_score
            })
        
        # Sort by score (descending)
        scored_articles.sort(key=lambda x: x["score"], reverse=True)
        
        # Apply min_score filter if specified
        if min_score:
            scored_articles = [sa for sa in scored_articles if sa["score"] >= min_score]
        
        # Take top_k results
        top_results = scored_articles[:top_k]
        
        # Format results to match expected structure
        docs = []
        for scored in top_results:
            article = scored["article"]
            
            # Combine all available content sources
            content = article.get("content", "")
            pdf_content = article.get("pdf_content", "")
            url_content = article.get("url_content", "")
            
            # Combine content (prioritize API content, then PDF, then URL)
            combined_content = content
            if pdf_content:
                combined_content += f"\n\n{pdf_content}"
            if url_content:
                combined_content += f"\n\n{url_content}"
            
            docs.append({
                "id": article.get("id", ""),
                "title": article.get("title", ""),
                "url": article.get("url", ""),
                "summary": article.get("summary", ""),
                "content": combined_content,  # Includes all content sources
                "score": scored["score"]
            })
        
        print(f"[+] Found {len(docs)} relevant articles (top score: {docs[0]['score']:.3f if docs else 0})")
        return docs
    
    except Exception as e:
        print(f"[!] Search error: {str(e)}")
        import traceback
        traceback.print_exc()
        return []




def format_context_for_llm(search_results: List[Dict], max_tokens: int = 1200) -> str:
    """
    Format search results into context string for LLM.
    
    Args:
        search_results: List of search result dicts
        max_tokens: Maximum tokens for context (rough word limit)
    
    Returns:
        Formatted context string
    """
    if not search_results:
        return "No relevant information found."
    
    context_parts = []
    token_count = 0
    
    for i, doc in enumerate(search_results, 1):
        title = doc.get("title", "Unknown")
        url = doc.get("url", "")
        content = doc.get("content", doc.get("summary", ""))
        
        # Estimate tokens (rough: 1 token ≈ 0.75 words)
        chunk_words = len(content.split())
        if token_count + chunk_words > max_tokens:
            break
        
        context_parts.append(f"[{i}] {title}\n{content}\nSource: {url}\n")
        token_count += chunk_words
    
    return "\n".join(context_parts)
