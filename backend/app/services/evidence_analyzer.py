import re
import logging
from typing import Dict, List
from datetime import datetime

logger = logging.getLogger(__name__)

class EvidenceAnalyzer:
    """Analyze evidence quality and relevance"""
    
    def __init__(self):
        # Source reliability scores (0-1)
        self.source_reliability = {
            'BBC News': 0.95,
            'Reuters': 0.95,
            'Associated Press': 0.92,
            'Wikipedia': 0.85,
            'Google FactCheck': 0.90,
            'Al Jazeera': 0.88,
            'The Guardian': 0.87,
            'New York Times': 0.93,
            'CNN': 0.86,
            'Fox News': 0.70,
            'Unknown': 0.50
        }
    
    def analyze_evidence_set(self, evidence_list: List[Dict], claim: str) -> Dict:
        """Analyze a set of evidence for a claim"""
        if not evidence_list:
            return {'quality_score': 0.0, 'issues': ['No evidence']}
        
        scores = {
            'source_reliability': 0.0,
            'relevance': 0.0,
            'recency': 0.0,
            'consistency': 0.0
        }
        
        # Analyze each piece of evidence
        for evidence in evidence_list:
            # Source reliability
            source = evidence.get('source', 'Unknown')
            reliability = self.source_reliability.get(source, 0.6)
            scores['source_reliability'] += reliability
        
        # Average source reliability
        scores['source_reliability'] /= len(evidence_list)
        
        # Relevance analysis
        claim_keywords = set(re.findall(r'\b[a-z]{4,}\b', claim.lower()))
        total_relevance = 0
        
        for evidence in evidence_list:
            evidence_text = evidence.get('text', evidence.get('title', ''))
            evidence_words = set(re.findall(r'\b[a-z]{4,}\b', evidence_text.lower()))
            
            common = claim_keywords.intersection(evidence_words)
            relevance = len(common) / max(len(claim_keywords), 1)
            total_relevance += relevance
        
        scores['relevance'] = total_relevance / len(evidence_list)
        
        # Consistency check (do sources agree?)
        if len(evidence_list) >= 2:
            # Simple consistency check
            main_entities = self._extract_main_entities(claim)
            consistent_count = 0
            
            for evidence in evidence_list:
                if any(entity in evidence.get('text', '') for entity in main_entities):
                    consistent_count += 1
            
            scores['consistency'] = consistent_count / len(evidence_list)
        
        # Calculate overall quality score
        weights = {
            'source_reliability': 0.4,
            'relevance': 0.3,
            'consistency': 0.2,
            'recency': 0.1
        }
        
        quality_score = sum(scores[key] * weights[key] for key in scores)
        
        return {
            'quality_score': quality_score,
            'component_scores': scores,
            'evidence_count': len(evidence_list),
            'sources': list(set(e.get('source', 'Unknown') for e in evidence_list))
        }
    
    def _extract_main_entities(self, text: str) -> List[str]:
        """Extract main entities from text"""
        # Simple entity extraction (in production, use spaCy/NLTK)
        entities = []
        
        # Proper nouns (words starting with capital, not at start of sentence)
        words = text.split()
        for i, word in enumerate(words):
            if word[0].isupper() and i > 0 and len(word) > 2:
                entities.append(word)
        
        # Numbers and dates
        numbers = re.findall(r'\b\d{4}\b', text)  # Years
        entities.extend(numbers)
        
        return list(set(entities))

# Global instance
evidence_analyzer = EvidenceAnalyzer()