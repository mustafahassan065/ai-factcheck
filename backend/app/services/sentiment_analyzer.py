from textblob import TextBlob
import re
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

class SensationalismDetector:
    """Detect sensational/fake news patterns in text"""
    
    def __init__(self):
        self.sensational_patterns = [
            r'SHOCKING|BREAKING|URGENT|ALERT',
            r'\b(must read|you won\'t believe|going viral)\b',
            r'\d+\s*(reasons|ways|secrets)',
            r'doctors hate this|they don\'t want you to know',
            r'click here|read more|share this'
        ]
        
        self.fake_indicators = [
            r'100% guaranteed|miracle cure|instant results',
            r'government cover-up|hidden truth|mainstream media won\'t tell',
            r'earn \$?\d+,?000(?:\.\d+)?\s*(fast|quick|easy)',
            r'lose \d+\s*(pounds|kg)\s*in \d+\s*days'
        ]
    
    def analyze_claim(self, claim_text: str) -> Dict[str, any]:
        """Analyze claim for sensational/fake patterns"""
        
        # Check for ALL CAPS
        caps_words = re.findall(r'\b[A-Z]{3,}\b', claim_text)
        caps_ratio = len(caps_words) / max(len(claim_text.split()), 1)
        
        # Check sensational patterns
        sensational_score = 0
        for pattern in self.sensational_patterns:
            if re.search(pattern, claim_text, re.IGNORECASE):
                sensational_score += 0.2
        
        # Check fake indicators
        fake_score = 0
        for pattern in self.fake_indicators:
            if re.search(pattern, claim_text, re.IGNORECASE):
                fake_score += 0.3
        
        # Sentiment analysis
        blob = TextBlob(claim_text)
        polarity = blob.sentiment.polarity  # -1 to 1
        subjectivity = blob.sentiment.subjectivity  # 0 to 1
        
        # Calculate overall suspicion score
        suspicion_score = min(1.0, 
            (caps_ratio * 0.3) + 
            (sensational_score) + 
            (fake_score) + 
            (abs(polarity) * 0.2) + 
            (subjectivity * 0.2)
        )
        
        return {
            'suspicion_score': suspicion_score,
            'is_sensational': sensational_score > 0.4,
            'has_fake_indicators': fake_score > 0.3,
            'caps_ratio': caps_ratio,
            'sentiment_polarity': polarity,
            'subjectivity': subjectivity,
            'suggested_action': 'verify_carefully' if suspicion_score > 0.5 else 'normal_verification'
        }

sensationalism_detector = SensationalismDetector()