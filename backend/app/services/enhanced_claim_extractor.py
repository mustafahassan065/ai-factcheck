import spacy
import re
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class EnhancedClaimExtractor:
    def __init__(self):
        try:
            self.nlp = spacy.load("en_core_web_sm")
            logger.info("Enhanced claim extractor loaded")
        except:
            self.nlp = None
            logger.warning("spaCy not available, using regex fallback")
        
        # Factual claim patterns
        self.factual_patterns = [
            # Date/Year claims
            (r'\b(in|during|on)\s+(\d{4})\b', 'temporal'),
            # Percentage claims
            (r'\b(\d+\.?\d*)\s*(percent|percentage|%)\b', 'statistical'),
            # Comparison claims
            (r'\b(more than|less than|over|under)\s+(\d+)\b', 'comparative'),
            # Achievement claims
            (r'\b(won|achieved|received|awarded)\b.*\b(in|during)\s+(\d{4})\b', 'achievement'),
            # Leadership claims
            (r'\b(under the|led by|captained by)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b', 'leadership')
        ]
    
    def extract_factual_claims(self, text: str) -> List[Dict[str, Any]]:
        """Extract factual claims with context"""
        claims = []
        
        # Use spaCy if available
        if self.nlp:
            doc = self.nlp(text)
            
            for sent in doc.sents:
                sent_text = sent.text.strip()
                if len(sent_text) < 20:
                    continue
                
                # Check for factual indicators
                has_date = any(ent.label_ == 'DATE' for ent in sent.ents)
                has_cardinal = any(ent.label_ == 'CARDINAL' for ent in sent.ents)
                has_person = any(ent.label_ == 'PERSON' for ent in sent.ents)
                has_event = any(ent.label_ == 'EVENT' for ent in sent.ents)
                
                # Calculate confidence
                confidence = 0.0
                if has_date:
                    confidence += 0.3
                if has_cardinal:
                    confidence += 0.2
                if has_person or has_event:
                    confidence += 0.2
                if 'be' in sent_text.lower() or 'have' in sent_text.lower():
                    confidence += 0.3
                
                if confidence >= 0.5:
                    claims.append({
                        'text': sent_text,
                        'confidence': confidence,
                        'type': 'declarative',
                        'entities': [{'text': ent.text, 'label': ent.label_} for ent in sent.ents],
                        'context': self._get_context(doc, sent)
                    })
        
        # Fallback to pattern matching
        if not claims:
            claims = self._extract_by_patterns(text)
        
        return claims
    
    def _extract_by_patterns(self, text: str) -> List[Dict]:
        """Extract claims using regex patterns"""
        claims = []
        sentences = re.split(r'[.!?]+', text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 15:
                continue
            
            for pattern, claim_type in self.factual_patterns:
                matches = re.findall(pattern, sentence, re.IGNORECASE)
                if matches:
                    claims.append({
                        'text': sentence,
                        'confidence': 0.7,
                        'type': claim_type,
                        'pattern_matched': pattern,
                        'matches': matches
                    })
                    break
        
        return claims
    
    def _get_context(self, doc, sent) -> str:
        """Get surrounding context for a sentence"""
        try:
            sent_index = list(doc.sents).index(sent)
            start = max(0, sent_index - 1)
            end = min(len(list(doc.sents)), sent_index + 2)
            
            context_sents = list(doc.sents)[start:end]
            return ' '.join([s.text for s in context_sents])
        except:
            return ""

enhanced_claim_extractor = EnhancedClaimExtractor()