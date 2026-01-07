import requests
import logging
import re
from typing import Dict, List
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

class DuckDuckGoService:
    """Service for querying DuckDuckGo Instant Answers"""
    
    def __init__(self):
        self.base_url = "https://api.duckduckgo.com/"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def get_instant_answer(self, query: str) -> Dict:
        """Get instant answer from DuckDuckGo"""
        try:
            params = {
                'q': query,
                'format': 'json',
                'no_html': '1',
                'skip_disambig': '1'
            }
            
            response = requests.get(
                self.base_url, 
                params=params, 
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Extract useful information
                result = {
                    'abstract': data.get('Abstract', ''),
                    'abstract_text': data.get('AbstractText', ''),
                    'answer': data.get('Answer', ''),
                    'definition': data.get('Definition', ''),
                    'related_topics': []
                }
                
                # Extract related topics
                for topic in data.get('RelatedTopics', []):
                    if 'Text' in topic:
                        result['related_topics'].append(topic['Text'])
                
                return result
        except Exception as e:
            logger.error(f"Error querying DuckDuckGo: {e}")
        
        return {}
    
    def verify_claim(self, claim_text: str) -> Dict[str, any]:
        """Verify claim using DuckDuckGo"""
        logger.info(f"Checking DuckDuckGo for: {claim_text}")
        
        # Optimize query
        query = claim_text + " facts"
        result = self.get_instant_answer(query)
        
        evidence = []
        confidence = 0.0
        
        # Check if answer directly confirms
        if result.get('answer'):
            answer_lower = result['answer'].lower()
            claim_keywords = set(re.findall(r'\b[a-z]{4,}\b', claim_text.lower()))
            answer_keywords = set(re.findall(r'\b[a-z]{4,}\b', answer_lower))
            
            overlap = claim_keywords.intersection(answer_keywords)
            if len(overlap) >= 2:
                evidence.append({
                    'source': 'DuckDuckGo Instant Answer',
                    'text': result['answer'][:200]
                })
                confidence += 0.4
        
        # Check abstract
        if result.get('abstract_text'):
            abstract_lower = result['abstract_text'].lower()
            if any(keyword in abstract_lower for keyword in ['true', 'correct', 'accurate', 'won', 'champion']):
                evidence.append({
                    'source': 'DuckDuckGo Abstract',
                    'text': result['abstract_text'][:300]
                })
                confidence += 0.3
        
        return {
            'verified': len(evidence) > 0,
            'confidence': min(confidence, 1.0),
            'evidence': evidence,
            'method': 'duckduckgo_verification'
        }

duckduckgo_service = DuckDuckGoService()