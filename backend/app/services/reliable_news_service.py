import requests
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import re

logger = logging.getLogger(__name__)

class ReliableNewsService:
    def __init__(self):
        # Use these working RSS feeds instead
        self.bbc_rss = "https://feeds.bbci.co.uk/news/rss.xml"
        self.ap_rss = "https://rsshub.app/ap/top-news"  # Alternative to Reuters
        self.aljazeera_rss = "https://www.aljazeera.com/xml/rss/all.xml"
        
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def search_reliable_sources(self, claim: str) -> List[Dict]:
        """Search multiple reliable sources"""
        results = []
        
        keywords = self._extract_keywords(claim)
        
        # Try BBC
        bbc_results = self._search_rss(self.bbc_rss, keywords, "BBC News")
        if bbc_results:
            results.extend(bbc_results)
        
        # Try AP News (alternative to Reuters)
        ap_results = self._search_rss(self.ap_rss, keywords, "AP News")
        if ap_results:
            results.extend(ap_results)
        
        # Try Al Jazeera
        aj_results = self._search_rss(self.aljazeera_rss, keywords, "Al Jazeera")
        if aj_results:
            results.extend(aj_results)
        
        return results
    
    def _search_rss(self, rss_url: str, keywords: List[str], source_name: str) -> List[Dict]:
        """Search any RSS feed"""
        try:
            response = requests.get(rss_url, headers=self.headers, timeout=10)
            if response.status_code == 200:
                import xml.etree.ElementTree as ET
                root = ET.fromstring(response.content)
                
                articles = []
                for item in root.findall('.//item'):
                    title = item.find('title').text if item.find('title') is not None else ""
                    description = item.find('description').text if item.find('description') is not None else ""
                    link = item.find('link').text if item.find('link') is not None else ""
                    
                    # Check keyword matches
                    content = f"{title} {description}".lower()
                    matches = sum(1 for kw in keywords if kw in content)
                    
                    if matches >= 2:  # Good match
                        articles.append({
                            'source': source_name,
                            'title': title,
                            'url': link,
                            'description': description[:200],
                            'relevance_score': matches / len(keywords),
                            'reliability': 0.9 if source_name == "BBC News" else 0.85
                        })
                
                return articles
        except Exception as e:
            logger.debug(f"Error searching {source_name}: {e}")
        
        return []
    
    def _search_reuters(self, keywords: List[str]) -> List[Dict]:
        """Search Reuters RSS"""
        try:
            response = requests.get(self.reuters_rss, headers=self.headers, timeout=10)
            if response.status_code == 200:
                import xml.etree.ElementTree as ET
                root = ET.fromstring(response.content)
                
                articles = []
                for item in root.findall('.//item'):
                    title = item.find('title').text if item.find('title') is not None else ""
                    description = item.find('description').text if item.find('description') is not None else ""
                    
                    content = f"{title} {description}".lower()
                    matches = sum(1 for kw in keywords if kw in content)
                    
                    if matches >= 2:
                        articles.append({
                            'source': 'Reuters',
                            'title': title,
                            'url': item.find('link').text if item.find('link') is not None else "",
                            'date': item.find('pubDate').text if item.find('pubDate') is not None else "",
                            'relevance_score': matches / len(keywords),
                            'reliability': 0.95  # Reuters is very reliable
                        })
                
                logger.info(f"Found {len(articles)} relevant Reuters articles")
                return articles
        except Exception as e:
            logger.error(f"Error searching Reuters: {e}")
        
        return []
    
    def _extract_keywords(self, claim: str) -> List[str]:
     """Simple keyword extraction"""
    
    
    # Remove common words
     stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 
                 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were'}
    
    # Get all words longer than 3 characters
     words = re.findall(r'\b[a-zA-Z]{4,}\b', claim.lower())
    
    # Remove stop words
     keywords = [w for w in words if w not in stop_words]
    
    # Prioritize nouns (simple heuristic: words that aren't verbs)
    # In production, use spaCy/NLTK for better extraction
     return keywords[:5]  # Return top 5 keywords
    
    def verify_claim(self, claim: str) -> Dict:
        """Verify claim against reliable news sources"""
        logger.info(f"ReliableNews verifying: {claim[:50]}...")
        
        articles = self.search_reliable_sources(claim)
        
        if not articles:
            return {
                'verified': False,
                'confidence': 0.1,
                'method': 'no_reliable_news'
            }
        
        # Calculate confidence based on matches and source reliability
        total_relevance = sum(a['relevance_score'] for a in articles)
        avg_reliability = sum(a['reliability'] for a in articles) / len(articles)
        
        confidence = min(0.95, (total_relevance * 0.5) + (avg_reliability * 0.5))
        
        return {
            'verified': True,
            'confidence': confidence,
            'evidence': articles[:3],
            'method': 'reliable_news_verification',
            'sources_checked': ['BBC', 'Reuters']
        }

# Create global instance
reliable_news_service = ReliableNewsService()