import wikipediaapi
import requests
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import re
from ratelimit import limits, sleep_and_retry

logger = logging.getLogger(__name__)

class WikipediaService:
    def __init__(self):
        # FIX: Initialize cache FIRST
        self.cache = {}
        self.cache_duration = timedelta(hours=6)
        self.nlp_sm = None
        
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "AI_FactCheck_Bot/1.0 (https://yourdomain.com; contact@yourdomain.com)",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
            "Python-urllib/3.10",
            "ResearchBot/1.0 (Educational Use)"
        ]
        
        import random
        self.user_agent = random.choice(user_agents)
        
        self.wiki = wikipediaapi.Wikipedia(
            language='en',
            extract_format=wikipediaapi.ExtractFormat.WIKI,
            user_agent=self.user_agent
        )
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': self.user_agent,
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.5',
        })
        
        logger.info(f"✅ WikipediaService initialized with cache")

    @sleep_and_retry
    @limits(calls=30, period=60)
    def search_wikipedia(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Search Wikipedia for relevant articles"""
        try:
            # Check cache first
            cache_key = f"search:{query}"
            if cache_key in self.cache:
                cached_data, cached_time = self.cache[cache_key]
                if datetime.now() - cached_time < self.cache_duration:
                    return cached_data
            
            logger.info(f"Searching Wikipedia for: '{query}'")
            
            search_url = "https://en.wikipedia.org/w/api.php"
            params = {
                'action': 'query',
                'format': 'json',
                'list': 'search',
                'srsearch': query,
                'srlimit': max_results,
                'srprop': 'snippet',
                'utf8': 1
            }
            
            response = self.session.get(search_url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                search_items = data.get('query', {}).get('search', [])
                
                search_results = []
                for item in search_items:
                    title = item.get('title', '')
                    snippet = item.get('snippet', '')
                    
                    # Clean HTML from snippet
                    snippet = re.sub(r'<[^>]+>', '', snippet)
                    
                    search_results.append({
                        'title': title,
                        'snippet': snippet,
                        'url': f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}",
                        'relevance': 0.7
                    })
                
                # Cache results
                self.cache[cache_key] = (search_results, datetime.now())
                logger.info(f"Found {len(search_results)} Wikipedia results")
                return search_results
                
        except Exception as e:
            logger.error(f"Error searching Wikipedia: {e}")
        
        return []
    
    def get_article_content(self, title: str) -> Optional[Dict[str, Any]]:
        """Get article content"""
        try:
            cache_key = f"article:{title}"
            if cache_key in self.cache:
                cached_data, cached_time = self.cache[cache_key]
                if datetime.now() - cached_time < self.cache_duration:
                    return cached_data
            
            page = self.wiki.page(title)
            if not page.exists():
                return None
            
            article_data = {
                'title': page.title,
                'url': page.fullurl,
                'summary': page.summary[:500] if page.summary else '',
                'exists': True
            }
            
            self.cache[cache_key] = (article_data, datetime.now())
            return article_data
            
        except Exception as e:
            logger.error(f"Error getting Wikipedia article: {e}")
            return None
    
    def verify_claim(self, claim_text: str) -> Dict[str, Any]:
        """Simple Wikipedia verification"""
        try:
            logger.info(f"Wikipedia verifying: {claim_text[:50]}...")
            
            # Search for relevant articles
            search_results = self.search_wikipedia(claim_text, max_results=3)
            
            if not search_results:
                return {
                    'verified': False,
                    'confidence': 0.1,
                    'evidence': [],
                    'method': 'wikipedia_no_results'
                }
            
            evidence = []
            for result in search_results:
                evidence.append({
                    'title': result['title'],
                    'snippet': result['snippet'][:150],
                    'url': result['url'],
                    'source': 'wikipedia'
                })
            
            return {
                'verified': True,
                'confidence': 0.6,
                'evidence': evidence,
                'method': 'wikipedia_search'
            }
            
        except Exception as e:
            logger.error(f"Error in Wikipedia verification: {e}")
            return {
                'verified': False,
                'confidence': 0.1,
                'method': f'wikipedia_error'
            }
    
    def extract_factual_sentences(self, text: str, claim: str) -> List[str]:
     """Extract factual sentences relevant to claim"""
    # Split into sentences
     sentences = re.split(r'[.!?]+', text)
    
     relevant_sentences = []
     claim_words = set(re.findall(r'\b[a-z]{4,}\b', claim.lower()))
    
     for sentence in sentences:
        if len(sentence.strip()) < 20:
            continue
        
        sentence_words = set(re.findall(r'\b[a-z]{4,}\b', sentence.lower()))
        common_words = claim_words.intersection(sentence_words)
        
        # If at least 2 important words match
        if len(common_words) >= 2:
            # Check if it's a factual statement (not opinion)
            if self._is_factual_statement(sentence):
                relevant_sentences.append(sentence.strip())
    
     return relevant_sentences[:5]  # Top 5 most relevant

    def _is_factual_statement(self, sentence: str) -> bool:
      
    # Factual indicators
     factual_indicators = [
        r'\b(is|are|was|were)\s+(the|a|an)?\s+[A-Z]',
        r'\b(has|have|had)\s+',
        r'\b(according to|reports show|studies indicate|data shows)\b',
        r'\b(\d{4})\b',  # Years
        r'\b(percent|percentage|%\b)',
        r'\bwon|lost|defeated|elected|appointed\b'
    ]
    
     return any(re.search(pattern, sentence, re.IGNORECASE) 
               for pattern in factual_indicators)

    def enhanced_verify_claim(self, claim: str) -> Dict:
     """Enhanced Wikipedia verification with better evidence extraction"""
     try:
        # Get search results
        search_results = self.search_wikipedia(claim, max_results=5)
        
        if not search_results:
            return {
                'verified': False,
                'confidence': 0.2,
                'method': 'wikipedia_no_results'
            }
        
        all_evidence = []
        
        for result in search_results[:3]:  # Check top 3 results
            title = result['title']
            
            # Get full article
            article = self.get_article_content(title)
            if article and article.get('summary'):
                # Extract factual sentences
                factual_sentences = self.extract_factual_sentences(
                    article['summary'], 
                    claim
                )
                
                for sentence in factual_sentences:
                    # Calculate relevance
                    claim_words = set(re.findall(r'\b\w+\b', claim.lower()))
                    sent_words = set(re.findall(r'\b\w+\b', sentence.lower()))
                    relevance = len(claim_words.intersection(sent_words)) / max(len(claim_words), 1)
                    
                    if relevance > 0.3:  # Significant relevance
                        all_evidence.append({
                            'text': sentence[:200],
                            'source': title,
                            'url': article['url'],
                            'relevance': relevance
                        })
        
        if all_evidence:
            # Calculate confidence based on evidence quality
            avg_relevance = sum(e['relevance'] for e in all_evidence) / len(all_evidence)
            confidence = min(0.9, 0.5 + (avg_relevance * 0.4))
            
            return {
                'verified': True,
                'confidence': confidence,
                'evidence': all_evidence[:3],  # Top 3 evidence pieces
                'method': 'wikipedia_enhanced_verification'
            }
        else:
            return {
                'verified': False,
                'confidence': 0.3,
                'method': 'wikipedia_no_matching_facts'
            }
            
     except Exception as e:
        logger.error(f"Error in enhanced Wikipedia verification: {e}")
        return {
            'verified': False,
            'confidence': 0.1,
            'method': f'wikipedia_error: {str(e)[:100]}'
        }

# Create global instance
wikipedia_service = WikipediaService()