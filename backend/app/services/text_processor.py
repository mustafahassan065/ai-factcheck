import logging
import re
from app.services.enhanced_claim_extractor import enhanced_claim_extractor

logger = logging.getLogger(__name__)

class TextProcessor:
    """
    Acts as a bridge between the API and the EnhancedClaimExtractor.
    Ensures text is cleaned and claims are formatted correctly.
    """
    
    def process_text(self, text: str, max_claims: int = 10):
        try:
            if not text:
                return []
                
            # 1. Clean text
            text = text.strip()
            logger.info(f"📝 Processing text of length: {len(text)}")
            
            # 2. Use the enhanced extractor
            logger.info("🔍 Using enhanced claim extractor...")
            raw_claims = enhanced_claim_extractor.extract_factual_claims(text)
            
            # If no claims found with NLP, use simple sentence splitting as fallback
            if not raw_claims:
                logger.warning("❌ No claims extracted with NLP, using fallback extraction")
                raw_claims = self._fallback_extraction(text)
            
            # 3. Format for the pipeline
            formatted_claims = []
            for c in raw_claims[:max_claims]:
                claim_text = c.get('text', '').strip()
                if not claim_text or len(claim_text) < 10:
                    continue
                    
                formatted_claims.append({
                    "text": claim_text,
                    "confidence_score": c.get('confidence', 0.5),
                    "context": c.get('context', ''),
                    "metadata": {
                        "type": c.get('type', 'general'),
                        "entities": c.get('entities', [])
                    }
                })
            
            logger.info(f"✅ Found {len(formatted_claims)} formatted claims")
            
            # If still no claims, create one from the entire text
            if not formatted_claims and len(text) > 20:
                logger.warning("⚠️ No claims found, creating full text claim")
                formatted_claims.append({
                    "text": text[:500],
                    "confidence_score": 1.0,
                    "context": "Full text",
                    "metadata": {"type": "full_text_fallback"}
                })
            
            return formatted_claims
            
        except Exception as e:
            logger.error(f"❌ Error in text processing: {e}", exc_info=True)
            # Fallback: Treat the whole text as one claim if extraction fails
            if len(text) > 5:
                return [{
                    "text": text[:500],
                    "confidence_score": 1.0,
                    "context": "Full text fallback",
                    "metadata": {"type": "error_fallback"}
                }]
            return []
    
    def _fallback_extraction(self, text: str):
        """Fallback claim extraction using simple sentence splitting"""
        # Split by sentences
        sentences = re.split(r'[.!?]+', text)
        
        claims = []
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:
                continue
                
            # Check if it looks like a factual claim
            has_number = any(char.isdigit() for char in sentence)
            has_date = re.search(r'\b\d{4}\b', sentence)
            has_verb = re.search(r'\b(is|are|was|were|has|have|had|can|will|did|do)\b', sentence, re.IGNORECASE)
            has_proper_noun = re.search(r'\b[A-Z][a-z]+\b', sentence)
            
            # More lenient: accept sentences with verbs or proper nouns
            if (has_verb or has_proper_noun):
                confidence = 0.6
                if has_number or has_date:
                    confidence = 0.8
                    
                claims.append({
                    'text': sentence,
                    'confidence': confidence,
                    'type': 'declarative',
                    'context': sentence[:100]
                })
        
        logger.info(f"📝 Fallback extracted {len(claims)} claims")
        return claims

text_processor = TextProcessor()