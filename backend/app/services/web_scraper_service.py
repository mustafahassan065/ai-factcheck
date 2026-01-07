import requests
import logging
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

class WebScraperService:
    """Fallback service to scrape news websites directly"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.trusted_sources = [
            'reuters.com', 'apnews.com', 'bbc.com', 'aljazeera.com',
            'theguardian.com', 'nytimes.com', 'washingtonpost.com'
        ]
    
    def search_google_news(self, query: str, max_results: int = 5) -> List[Dict]:
        """Scrape Google News for recent articles"""
        try:
            search_url = "https://www.google.com/search"
            params = {
                'q': f'{query} news',
                'tbm': 'nws',
                'num': max_results
            }
            
            response = requests.get(search_url, params=params, 
                                   headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                articles = []
                
                for item in soup.select('div.SoaBEf'):
                    title_elem = item.select_one('div.n0jPhd')
                    source_elem = item.select_one('div.MgUUmf span')
                    link_elem = item.select_one('a')
                    snippet_elem = item.select_one('div.GI74Re')
                    
                    if title_elem and link_elem:
                        articles.append({
                            'title': title_elem.text,
                            'source': source_elem.text if source_elem else 'Unknown',
                            'url': link_elem['href'],
                            'snippet': snippet_elem.text if snippet_elem else '',
                            'method': 'google_news_scrape'
                        })
                
                return articles
        except Exception as e:
            logger.error(f"Error scraping Google News: {e}")
        
        return []
    
    def extract_article_content(self, url: str) -> Optional[Dict]:
        """Extract main content from news article"""
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Remove scripts, styles, nav elements
                for element in soup(['script', 'style', 'nav', 'footer', 'header']):
                    element.decompose()
                
                # Get main content (common patterns)
                content = ""
                
                # Try multiple common content selectors
                selectors = [
                    'article', 
                    'div.story-body',
                    'div.article-body',
                    'div.post-content',
                    'main',
                    '[role="main"]'
                ]
                
                for selector in selectors:
                    elements = soup.select(selector)
                    if elements:
                        content = ' '.join([e.get_text(strip=True) for e in elements])
                        break
                
                if not content:
                    # Fallback: get all paragraphs
                    paragraphs = soup.find_all('p')
                    content = ' '.join([p.get_text(strip=True) for p in paragraphs if len(p.get_text()) > 50])
                
                # Get title
                title = soup.find('title')
                title_text = title.get_text(strip=True) if title else ""
                
                return {
                    'title': title_text,
                    'content': content[:5000],  # Limit content
                    'url': url,
                    'success': True
                }
                
        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
        
        return None
    
    def verify_claim(self, claim_text: str) -> Dict[str, any]:
        """Verify claim by scraping news websites"""
        logger.info(f"Web scraping verification for: {claim_text[:100]}...")
        
        # Search Google News
        articles = self.search_google_news(claim_text, max_results=3)
        
        if not articles:
            return {
                'verified': False,
                'confidence': 0.1,
                'method': 'no_scraped_articles'
            }
        
        # Analyze articles
        evidence = []
        for article in articles:
            # Check if from trusted source
            is_trusted = any(source in article['url'] for source in self.trusted_sources)
            
            # Simple keyword matching
            claim_words = set(re.findall(r'\b[a-z]{4,}\b', claim_text.lower()))
            article_words = set(re.findall(r'\b[a-z]{4,}\b', 
                                         f"{article['title']} {article['snippet']}".lower()))
            
            overlap = claim_words.intersection(article_words)
            similarity = len(overlap) / max(len(claim_words), 1)
            
            if similarity > 0.3:
                evidence.append({
                    'title': article['title'],
                    'url': article['url'],
                    'source': article['source'],
                    'similarity': similarity,
                    'trusted': is_trusted
                })
        
        if evidence:
            trusted_count = sum(1 for e in evidence if e['trusted'])
            avg_similarity = sum(e['similarity'] for e in evidence) / len(evidence)
            
            confidence = 0.3 + (avg_similarity * 0.3) + (trusted_count * 0.2)
            confidence = min(confidence, 0.9)
            
            return {
                'verified': True,
                'confidence': confidence,
                'evidence': evidence,
                'method': 'web_scraping'
            }
        
        return {
            'verified': False,
            'confidence': 0.2,
            'method': 'no_matching_evidence'
        }

# Create global instance
web_scraper_service = WebScraperService()