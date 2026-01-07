import logging
from typing import Dict, Any, List
from datetime import datetime

# Import the new pipeline
from app.services.fact_verification_pipeline import smart_fact_verification_pipeline

logger = logging.getLogger(__name__)

class ClaimVerifier:
    def __init__(self):
        logger.info("🔧 Initializing Enhanced ClaimVerifier with Multi-Source Pipeline")
        self.pipeline = smart_fact_verification_pipeline
    
    def verify_claim_sync(self, claim_data: Dict[str, Any]) -> Dict[str, Any]:
        claim_text = claim_data['text']
        logger.info(f"🔍 Verifying: {claim_text}")
        
        # Use the new pipeline
        verification_result = self.pipeline.verify_claim(claim_text)
        
        # FIX: Merge properly with original claim data
        result = {
            'text': claim_text,
            'confidence_score': claim_data.get('confidence_score', 0.5),
            'context': claim_data.get('context', ''),
            'metadata': claim_data.get('metadata', {}),
            'confidence': verification_result.get('confidence', 0.0),
            'truth_level': verification_result.get('truth_level', 'unverified'),
            'claim_type': verification_result.get('claim_type', 'general'),
            'evidence_count': verification_result.get('evidence_count', 0),
            'evidence_samples': verification_result.get('evidence_samples', []),
            'suspicion_score': verification_result.get('suspicion_score', 0.0),
            'services_used': verification_result.get('services_used', []),
            'processing_time': verification_result.get('processing_time', 0.0),
            'processed_at': datetime.utcnow()
        }
        
        # Add metadata
        result['metadata'] = {
            'verification_method': 'multi_source_pipeline',
            'sources_checked': result.get('services_used', []),
            'evidence_count': result.get('evidence_count', 0),
            'claim_type': result.get('claim_type'),
            'suspicion_score': result.get('suspicion_score')
        }
        
        return result
    
    def verify_claims_batch(self, claims: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        results = []
        for claim in claims:
            try:
                result = self.verify_claim_sync(claim)
                results.append(result)
            except Exception as e:
                logger.error(f"Error verifying claim: {e}")
                # Add fallback result
                results.append({
                    'text': claim.get('text', ''),
                    'confidence': 0.1,
                    'truth_level': 'unverified',
                    'services_used': [],
                    'evidence_samples': [],
                    'processed_at': datetime.utcnow()
                })
        return results

claim_verifier = ClaimVerifier()