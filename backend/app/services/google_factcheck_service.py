import os
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import requests
from ratelimit import limits, sleep_and_retry
import re

logger = logging.getLogger(__name__)

class GoogleFactCheckService:
    # google_factcheck_service.py میں __init__ method کو update کریں
    def __init__(self, api_key: str = None):
    # Try multiple sources for API key
     self.api_key = api_key or os.getenv('GOOGLE_FACTCHECK_API_KEY') or os.getenv('GOOGLE_API_KEY')
    
    # Debug: Print key status
     if self.api_key:
        if len(self.api_key) > 30:  # Valid Google API keys are long
            print(f"✅ Google FactCheck API Key loaded successfully")
            logger.info(f"Google FactCheck API Key loaded: {self.api_key[:15]}...")
        else:
            print(f"⚠️ Google API Key seems short: {self.api_key}")
            logger.warning(f"Google API Key seems invalid (too short)")
     else:
        print("❌ Google FactCheck API Key NOT FOUND")
        logger.error("Google FactCheck API Key not found in environment")
    
     self.base_url = "https://factchecktools.googleapis.com/v1alpha1"
     self.cache = {}
     self.cache_duration = timedelta(hours=6)
    
     logger.info(f"Google FactCheck Service initialized. API Key: {'Present' if self.api_key else 'Missing'}")
    
    # services/google_factcheck_service.py میں یہ function update کریں
    def is_available(self) -> bool:
        """Check if Google FactCheck API is available"""
        if not self.api_key:
         logger.warning("Google FactCheck API key is missing")
         return False
    
    # Test the API key
        try:
         test_url = f"{self.base_url}/claims:search"
         params = {
            'key': self.api_key,
            'query': 'test',
            'pageSize': 1,
            'languageCode': 'en'
        }
        
         response = requests.get(test_url, params=params, timeout=10)
        
         if response.status_code == 200:
            logger.info("✅ Google FactCheck API is working")
            return True
         elif response.status_code == 403:
            logger.error("❌ Google FactCheck API key is invalid or quota exceeded")
            return False
         else:
            logger.warning(f"⚠️ Google FactCheck API status: {response.status_code}")
            return False
            
        except Exception as e:
         logger.error(f"❌ Google FactCheck API test failed: {e}")
         return False
    
    def clean_claim_for_search(self, claim_text: str) -> str:
        """Clean claim text for Google FactCheck search"""
        # Remove quotes and special characters
        text = re.sub(r'[^\w\s]', ' ', claim_text)
        
        # Remove common filler words
        filler_words = ['the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by']
        words = [word for word in text.split() if word.lower() not in filler_words]
        
        # Take key phrases (focus on entities and numbers)
        key_phrases = []
        for i, word in enumerate(words):
            if word.isdigit() or (word.replace('.', '').isdigit()):
                # Found a number, take context
                start = max(0, i - 2)
                end = min(len(words), i + 3)
                key_phrases.append(' '.join(words[start:end]))
        
        # If no numbers found, take important words
        if not key_phrases:
            important_words = [w for w in words if len(w) > 3][:5]
            key_phrases.append(' '.join(important_words))
        
        return key_phrases[0] if key_phrases else ' '.join(words[:7])
    
    @sleep_and_retry
    @limits(calls=1000, period=60)
    def search_claims(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Search for fact-checked claims using Google FactCheck API"""
        if not self.is_available():
            logger.warning("Google FactCheck API key not available")
            return []
        
        try:
            logger.info(f"Searching Google FactCheck for: {query}")
            
            # Check cache
            cache_key = f"google_search:{query}"
            if cache_key in self.cache:
                cached_data, cached_time = self.cache[cache_key]
                if datetime.now() - cached_time < self.cache_duration:
                    return cached_data
            
            # Prepare API request
            url = f"{self.base_url}/claims:search"
            params = {
                'key': self.api_key,
                'query': query,
                'languageCode': 'en',
                'maxAgeDays': 365,  # Look for claims within last year
                'pageSize': max_results,
                'offset': 0
            }
            
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                claims = data.get('claims', [])
                
                formatted_claims = []
                for claim in claims:
                    # Extract claim review
                    claim_review = claim.get('claimReview', [{}])[0]
                    
                    formatted_claim = {
                        'text': claim.get('text', ''),
                        'claimant': claim.get('claimant', 'Unknown'),
                        'claim_date': claim.get('claimDate', ''),
                        'review_title': claim_review.get('title', ''),
                        'review_url': claim_review.get('url', ''),
                        'review_publisher': claim_review.get('publisher', {}).get('name', ''),
                        'review_rating': claim_review.get('textualRating', ''),
                        'review_date': claim_review.get('reviewDate', ''),
                        'language': claim.get('languageCode', 'en')
                    }
                    
                    # Convert rating to score
                    rating_text = formatted_claim['review_rating'].lower()
                    if 'false' in rating_text:
                        formatted_claim['truth_score'] = 0.1
                    elif 'mostly false' in rating_text or 'misleading' in rating_text:
                        formatted_claim['truth_score'] = 0.3
                    elif 'half true' in rating_text or 'mixed' in rating_text:
                        formatted_claim['truth_score'] = 0.5
                    elif 'mostly true' in rating_text:
                        formatted_claim['truth_score'] = 0.7
                    elif 'true' in rating_text:
                        formatted_claim['truth_score'] = 0.9
                    else:
                        formatted_claim['truth_score'] = 0.5
                    
                    formatted_claims.append(formatted_claim)
                
                # Cache results
                self.cache[cache_key] = (formatted_claims, datetime.now())
                
                logger.info(f"Found {len(formatted_claims)} Google FactCheck results")
                return formatted_claims
            else:
                logger.error(f"Google FactCheck API error: {response.status_code} - {response.text[:200]}")
                return []
                
        except Exception as e:
            logger.error(f"Error searching Google FactCheck: {e}")
            return []
    
    def calculate_similarity(self, claim1: str, claim2: str) -> float:
        """Calculate similarity between two claims"""
        # Simple word overlap similarity
        words1 = set(claim1.lower().split())
        words2 = set(claim2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def verify_claim(self, claim_text: str) -> Dict[str, Any]:
        """Verify a claim using Google FactCheck API"""
        if not self.is_available():
            return {
                'verified': False,
                'confidence': 0.1,
                'sources': [],
                'evidence': [],
                'method': 'google_api_unavailable'
            }
        
        try:
            logger.info(f"Verifying claim with Google FactCheck: {claim_text[:100]}...")
            
            # Clean claim for search
            search_query = self.clean_claim_for_search(claim_text)
            
            # Search for similar claims
            similar_claims = self.search_claims(search_query, max_results=5)
            
            if not similar_claims:
                return {
                    'verified': False,
                    'confidence': 0.2,
                    'sources': [],
                    'evidence': [],
                    'method': 'google_no_results'
                }
            
            # Find best matching claim
            best_match = None
            best_similarity = 0
            
            for google_claim in similar_claims:
                similarity = self.calculate_similarity(claim_text, google_claim['text'])
                if similarity > best_similarity:
                    best_similarity = similarity
                    best_match = google_claim
            
            if best_match and best_similarity > 0.4:
                # Found a good match
                evidence = [{
                    'text': best_match['text'],
                    'source_title': f"{best_match['review_publisher']} - {best_match['review_title']}",
                    'source_url': best_match['review_url'],
                    'similarity': best_similarity,
                    'rating': best_match['review_rating'],
                    'source': 'google_factcheck'
                }]
                
                confidence = min(0.95, best_similarity * best_match['truth_score'] * 1.5)
                
                return {
                    'verified': True,
                    'confidence': confidence,
                    'truth_score': best_match['truth_score'],
                    'rating': best_match['review_rating'],
                    'sources': [{
                        'title': best_match['review_publisher'],
                        'url': best_match['review_url']
                    }],
                    'evidence': evidence,
                    'method': 'google_factcheck_match'
                }
            else:
                # No good match found
                return {
                    'verified': False,
                    'confidence': 0.3,
                    'sources': [],
                    'evidence': [],
                    'method': 'google_no_close_match'
                }
            
        except Exception as e:
            logger.error(f"Error in Google FactCheck verification: {e}")
            return {
                'verified': False,
                'confidence': 0.1,
                'sources': [],
                'evidence': [],
                'method': f'google_error: {str(e)}'
            }

# Create global instance
google_factcheck_service = GoogleFactCheckService()