import requests
import logging
from typing import Dict, Optional
from bs4 import BeautifulSoup
import re
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class URLFetcher:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.timeout = 15
        
        # Common news domains
        self.news_domains = [
            'bbc.com', 'bbc.co.uk', 'cnn.com', 'nytimes.com', 'reuters.com',
            'theguardian.com', 'washingtonpost.com', 'apnews.com', 'aljazeera.com',
            'dw.com', 'npr.org', 'wsj.com', 'bloomberg.com', 'forbes.com'
        ]
    
    def fetch_url_content(self, url: str) -> Optional[Dict[str, str]]:
        """Fetch and extract content from URL"""
        try:
            logger.info(f"🌐 Fetching URL: {url}")
            
            # Validate URL
            if not self._is_valid_url(url):
                logger.error(f"Invalid URL format: {url}")
                return None
            
            # Fetch HTML
            response = requests.get(
                url, 
                headers=self.headers, 
                timeout=self.timeout,
                allow_redirects=True
            )
            
            if response.status_code != 200:
                logger.error(f"HTTP {response.status_code} for URL: {url}")
                return None
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove unwanted elements
            for element in soup(['script', 'style', 'nav', 'footer', 'aside', 'header']):
                element.decompose()
            
            # Extract title
            title = self._extract_title(soup, url)
            
            # Extract main content
            content = self._extract_main_content(soup)
            
            if not content:
                logger.warning(f"No content extracted from: {url}")
                return None
            
            # Clean content
            content = self._clean_content(content)
            
            # Check if it's a news article
            is_news = self._is_news_article(url, soup)
            
            return {
                'url': url,
                'title': title,
                'content': content,
                'source': urlparse(url).netloc,
                'is_news': is_news,
                'content_length': len(content),
                'original_response': response
            }
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching URL: {url}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching URL {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error processing URL {url}: {e}")
            return None
    
    def _is_valid_url(self, url: str) -> bool:
        """Validate URL format"""
        try:
            result = urlparse(url)
            return all([result.scheme in ['http', 'https'], result.netloc])
        except:
            return False
    
    def _extract_title(self, soup, url: str) -> str:
        """Extract article title"""
        # Try multiple title selectors
        title_selectors = [
            ('h1', {'class': re.compile(r'headline|title|article-title')}),
            ('meta', {'property': 'og:title'}),
            ('meta', {'name': 'twitter:title'}),
            ('title', {}),
            ('h1', {}),
        ]
        
        for tag, attrs in title_selectors:
            element = soup.find(tag, attrs)
            if element:
                if tag == 'meta':
                    title = element.get('content', '').strip()
                else:
                    title = element.get_text().strip()
                if title and len(title) > 10:
                    return title[:500]
        
        # Fallback to URL
        return urlparse(url).path.replace('-', ' ').replace('/', ' ').title()[:200]
    
    def _extract_main_content(self, soup) -> str:
        """Extract main article content using multiple strategies"""
        
        # Strategy 1: Look for article tags
        article_tags = soup.find_all(['article', 'main', 'div'], 
                                    class_=re.compile(r'article|content|post|story|main'))
        
        # Strategy 2: Look for common content containers
        content_selectors = [
            ('div', {'class': re.compile(r'entry-content|post-content|body-content')}),
            ('div', {'itemprop': 'articleBody'}),
            ('div', {'id': re.compile(r'content|article|main')}),
        ]
        
        for tag, attrs in content_selectors:
            article_tags.extend(soup.find_all(tag, attrs))
        
        # Combine all content
        all_text = []
        for tag in article_tags:
            text = tag.get_text(separator=' ', strip=True)
            if len(text) > 100:  # Only consider substantial content
                all_text.append(text)
        
        if all_text:
            # Join and clean
            content = ' '.join(all_text)
            return self._clean_content(content)
        
        # Strategy 3: Fallback to body text
        body = soup.find('body')
        if body:
            # Remove navigation, headers, footers
            for nav in body.find_all(['nav', 'header', 'footer', 'aside']):
                nav.decompose()
            
            # Get paragraphs
            paragraphs = body.find_all(['p', 'h2', 'h3'])
            if paragraphs:
                content = ' '.join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])
                return self._clean_content(content)
        
        return ''
    
    def _clean_content(self, text: str) -> str:
        """Clean extracted text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common unwanted patterns
        patterns = [
            r'Advertisement',
            r'Sign up for.*newsletter',
            r'Subscribe to.*newsletter',
            r'Read more:',
            r'Click here.*',
            r'Share this article',
            r'Follow us on.*',
        ]
        
        for pattern in patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        return text.strip()
    
    def _is_news_article(self, url: str, soup) -> bool:
        """Check if URL is likely a news article"""
        # Check domain
        domain = urlparse(url).netloc.lower()
        if any(news_domain in domain for news_domain in self.news_domains):
            return True
        
        # Check HTML meta tags
        meta_news = soup.find('meta', {'property': 'og:type'})
        if meta_news and meta_news.get('content', '').lower() == 'article':
            return True
        
        # Check for article structured data
        article_schema = soup.find('script', {'type': 'application/ld+json'})
        if article_schema and '"@type":"NewsArticle"' in article_schema.text:
            return True
        
        # Check for common news patterns in URL
        news_patterns = r'/\d{4}/\d{2}/\d{2}/|/news/|/article/|/story/'
        if re.search(news_patterns, url):
            return True
        
        return False

# Global instance
url_fetcher = URLFetcher()