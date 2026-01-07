import requests
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import re

logger = logging.getLogger(__name__)

class GNewsService:
    """GNews API - FREE alternative to NewsAPI"""
    
    def __init__(self, api_key: str = None):
        # Get GNews API key from environment
        self.api_key = api_key or "cf7ab4526cce19d034766da21e61bbfd"  # Your existing key
        self.base_url = "https://gnews.io/api/v4"
        
        if self.api_key:
            logger.info("✅ GNews Service initialized")
        else:
            logger.warning("⚠️ GNews API key not configured")
    
    def is_available(self) -> bool:
        return bool(self.api_key)
    
    def search_news(self, query: str, max_results: int = 10) -> List[Dict]:
        """Search for news using GNews API"""
        if not self.is_available():
            return []
        
        try:
            # Clean query
            clean_query = self._clean_query(query)
            
            url = f"{self.base_url}/search"
            params = {
                'q': clean_query,
                'token': self.api_key,
                'lang': 'en',
                'max': max_results,
                'sortby': 'relevance'
            }
            
            logger.info(f"🔍 GNews searching: {clean_query}")
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                articles = data.get('articles', [])
                
                formatted_articles = []
                for article in articles:
                    formatted_articles.append({
                        'title': article.get('title', ''),
                        'description': article.get('description', ''),
                        'content': article.get('content', ''),
                        'url': article.get('url', ''),
                        'source': article.get('source', {}).get('name', ''),
                        'published_at': article.get('publishedAt', ''),
                        'image': article.get('image', '')
                    })
                
                logger.info(f"✅ Found {len(formatted_articles)} GNews articles")
                return formatted_articles
            else:
                logger.error(f"GNews error {response.status_code}: {response.text[:100]}")
                return []
                
        except Exception as e:
            logger.error(f"Error searching GNews: {e}")
            return []
    
    def _clean_query(self, query: str) -> str:
        """Clean query for better search results"""
        # Remove common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 
                     'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were'}
        
        words = query.split()
        keywords = [w for w in words if w.lower() not in stop_words and len(w) > 2]
        
        return ' '.join(keywords[:6])
    
    def verify_claim(self, claim_text: str) -> Dict[str, any]:
        """Verify claim using GNews"""
        logger.info(f"GNews verifying: {claim_text[:100]}...")
        
        if not self.is_available():
            return {
                'verified': False,
                'confidence': 0.1,
                'method': 'gnews_unavailable'
            }
        
        # Search for news
        articles = self.search_news(claim_text, max_results=5)
        
        if not articles:
            return {
                'verified': False,
                'confidence': 0.2,
                'method': 'no_news_found'
            }
        
        # Analyze articles
        supporting = []
        contradicting = []
        
        for article in articles:
            content = f"{article['title']} {article['description']} {article.get('content', '')}".lower()
            claim_lower = claim_text.lower()
            
            # Check keywords overlap
            claim_keywords = set([w for w in claim_lower.split() if len(w) > 3])
            content_keywords = set([w for w in content.split() if len(w) > 3])
            
            overlap = claim_keywords.intersection(content_keywords)
            similarity = len(overlap) / max(len(claim_keywords), 1)
            
            if similarity > 0.3:  # Good match
                # Check tone/context
                if any(word in content for word in ['true', 'confirmed', 'accurate', 'correct', 'won', 'champion']):
                    supporting.append({
                        'title': article['title'],
                        'url': article['url'],
                        'source': article['source'],
                        'similarity': similarity
                    })
                elif any(word in content for word in ['false', 'debunked', 'hoax', 'fake', 'misleading']):
                    contradicting.append({
                        'title': article['title'],
                        'url': article['url'],
                        'source': article['source'],
                        'similarity': similarity
                    })
        
        # Calculate confidence
        if supporting and not contradicting:
            confidence = min(0.9, 0.5 + (len(supporting) * 0.1))
            verified = True
        elif contradicting and not supporting:
            confidence = 0.1
            verified = False
        elif supporting and contradicting:
            confidence = 0.5
            verified = False
        else:
            confidence = 0.3
            verified = False
        
        return {
            'verified': verified,
            'confidence': confidence,
            'supporting_articles': supporting[:3],
            'contradicting_articles': contradicting[:3],
            'total_articles': len(articles),
            'method': 'gnews_verification'
        }

# Create global instance
gnews_service = GNewsService()