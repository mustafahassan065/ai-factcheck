import logging
from typing import Dict, List, Tuple
from datetime import datetime
import re
from app.utils.simple_cache import fact_cache
from app.services.reliable_news_service import reliable_news_service
from app.services.evidence_analyzer import evidence_analyzer

logger = logging.getLogger(__name__)

class SmartFactVerificationPipeline:
    """MAIN PIPELINE - Optimized for 80%+ accuracy on general news"""
    
    def __init__(self):
        # Import ALL available services
        from app.services.news_api_service import gnews_service
        from app.services.web_scraper_service import web_scraper_service
        from app.services.sentiment_analyzer import sensationalism_detector
        from app.services.google_factcheck_service import google_factcheck_service
        from app.services.wikipedia_service import wikipedia_service
        
        self.services = {
            'reliable_news': reliable_news_service,
            'newsapi': gnews_service,
            'web_scraper': web_scraper_service,
            'sensationalism': sensationalism_detector,
            'google_factcheck': google_factcheck_service,
            'wikipedia': wikipedia_service
        }
        self.verification_strategies = {
        'breaking_news': ['reliable_news', 'newsapi', 'web_scraper'],
        'political': ['google_factcheck', 'reliable_news', 'wikipedia'],
        'health': ['reliable_news', 'wikipedia', 'sensationalism'],
        'scientific': ['wikipedia', 'reliable_news'],
        'historical': ['wikipedia', 'reliable_news'],
        'general': ['reliable_news', 'wikipedia', 'newsapi']
    }
        
        # Claim type detection
        self.claim_patterns = {
            'breaking_news': [r'breaking', r'just in', r'latest', r'today', r'hours? ago'],
            'political': [r'president', r'prime minister', r'government', r'election', r'bill', r'law'],
            'health': [r'covid', r'vaccine', r'cure', r'study', r'research', r'disease', r'health'],
            'celebrity': [r'actor', r'actress', r'singer', r'star', r'hollywood', r'bollywood'],
            'sports': [r'match', r'game', r'won', r'lost', r'tournament', r'championship'],
            'science_tech': [r'discovered', r'invention', r'study shows', r'scientists', r'tech', r'ai']
        }
        
        logger.info("🚀 Smart Fact Verification Pipeline initialized")
    
    def classify_claim(self, claim_text: str) -> Dict[str, any]:
        """Classify claim type and choose best verification strategy"""
        claim_lower = claim_text.lower()
        
        # Detect claim type
        claim_type = 'general'
        confidence = 0.0
        
        for ctype, patterns in self.claim_patterns.items():
            for pattern in patterns:
                if re.search(pattern, claim_lower):
                    claim_type = ctype
                    confidence = 0.7
                    break
        
        # Check if it's breaking news (recent)
        time_indicators = ['today', 'yesterday', 'this week', 'hours ago', 'just']
        is_recent = any(indicator in claim_lower for indicator in time_indicators)
        
        # Choose verification strategy
        if claim_type == 'breaking_news' or is_recent:
            strategy = ['reliable_news','newsapi', 'web_scraper']  # News APIs for recent claims
            priority = 'recency'
        elif claim_type == 'political':
            strategy = ['google_factcheck','reliable_news', 'wikipedia']
            priority = 'authority'
        elif claim_type == 'health':
            strategy = ['reliable_news', 'wikipedia', 'sensationalism']  # Health claims often fake
            priority = 'accuracy'
        elif claim_type == 'sports':
            strategy = ['wikipedia','newsapi']
            priority = 'historical_accuracy'
        else:
            strategy = ['reliable_news','newsapi', 'wikipedia', 'web_scraper']
            priority = 'general'
        
        return {
            'type': claim_type,
            'confidence': confidence,
            'is_recent': is_recent,
            'verification_strategy': strategy,
            'priority': priority
        }
    
    def verify_claim(self, claim_text: str) -> Dict[str, any]:
        """Main verification method - SMART routing"""
        logger.info(f"🔍 SMART verification for: {claim_text[:100]}...")
        
        start_time = datetime.now()
        
        # Step 1: Classify claim
        classification = self.classify_claim(claim_text)
        strategy = classification['verification_strategy']
        
        logger.info(f"📋 Claim classified as: {classification['type']}")
        logger.info(f"🎯 Using strategy: {strategy}")
        
        # Step 2: Check for sensational/fake patterns
        sensational_result = self.services['sensationalism'].analyze_claim(claim_text)
        
        if sensational_result['suspicion_score'] > 0.7:
            logger.warning(f"⚠️ HIGH suspicion score: {sensational_result['suspicion_score']:.2f}")
            # For highly suspicious claims, be more conservative
        
        # Step 3: Execute verification strategy
        all_results = {}
        all_evidence = []
        total_confidence = 0
        services_used = 0
    
        for service_name in strategy:
         if service_name in self.services:
            try:
                logger.info(f"  → Checking {service_name}...")
                
                if service_name == 'sensationalism':
                    result = sensational_result
                    result['confidence'] = 1.0 - result['suspicion_score']
                else:
                    result = self.services[service_name].verify_claim(claim_text)
                
                all_results[service_name] = result
                
                # Collect evidence - convert to strings
                if 'evidence' in result:
                    for evidence in result['evidence']:
                        if isinstance(evidence, dict):
                            # Extract useful information
                            evidence_str = evidence.get('text') or evidence.get('title') or evidence.get('snippet')
                            if evidence_str:
                                all_evidence.append({
                                    'text': evidence_str[:150],
                                    'source': evidence.get('source', service_name),
                                    'url': evidence.get('url', '')
                                })
                        elif isinstance(evidence, str):
                            all_evidence.append({
                                'text': evidence[:150],
                                'source': service_name,
                                'url': ''
                            })
                elif 'supporting_articles' in result and result['supporting_articles']:
                    for article in result['supporting_articles']:
                        if isinstance(article, dict):
                            all_evidence.append({
                                'text': article.get('title', '')[:100],
                                'source': article.get('source', service_name),
                                'url': article.get('url', '')
                            })
                
                # Add to confidence calculation
                if 'confidence' in result:
                    total_confidence += result['confidence']
                    services_used += 1
                    
            except Exception as e:
                logger.error(f"Error with {service_name}: {e}")
                all_results[service_name] = {'error': str(e), 'confidence': 0.0}
        
        # Step 4: Calculate overall confidence (weighted)
        overall_confidence = 0.0
        
        if services_used > 0:
            # Base average
            base_avg = total_confidence / services_used
            
            # Adjust based on evidence count
            evidence_boost = min(0.3, len(all_evidence) * 0.05)
            
            # Adjust based on sensationalism
            sensational_adjust = 0.0
            if sensational_result['suspicion_score'] > 0.6:
                sensational_adjust = -0.2  # Reduce confidence for suspicious claims
            
            overall_confidence = base_avg + evidence_boost + sensational_adjust
            overall_confidence = max(0.0, min(1.0, overall_confidence))
        
        # Step 5: Determine truth level
        truth_level = self._determine_truth_level(overall_confidence, len(all_evidence), 
                                                 sensational_result['suspicion_score'])
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Step 6: Compile final result
        result = {
        'claim': claim_text,
        'verified': overall_confidence > 0.6,
        'confidence': overall_confidence,
        'truth_level': truth_level,
        'claim_type': classification['type'],
        'evidence_count': len(all_evidence),
        'evidence_samples': all_evidence[:3],  # Top 3 evidence pieces
        'suspicion_score': sensational_result['suspicion_score'],
        'services_used': list(all_results.keys()),
        'processing_time': processing_time,
        'timestamp': datetime.now().isoformat()
    }
        
        # Log result
        logger.info(f"✅ Verification complete: {truth_level} ({overall_confidence:.1%} confidence)")
        logger.info(f"   Evidence: {len(all_evidence)} items, Time: {processing_time:.1f}s")
        
        return result
    
    # In the _determine_truth_level method, update:
    # Update the _determine_truth_level method
    def _determine_truth_level(self, confidence: float, evidence_count: int, 
                          suspicion: float) -> str:
     """Determine final truth level"""
    
     if evidence_count == 0:
        return 'unverified'
    
     if suspicion > 0.7 and confidence < 0.7:
        return 'likely_false'
    
    # FIX: Return consistent truth level format (snake_case)
     if confidence >= 0.8:
        return 'true'
     elif confidence >= 0.6:
        return 'probably_true'  # Changed from probablytrue
     elif confidence >= 0.4:
        return 'mixed'
     elif confidence >= 0.2:
        return 'probably_false'  # Changed from probablyfalse
     else:
        return 'false'
    
    def verify_claims_batch(self, claims: List[str]) -> List[Dict]:
        """Verify multiple claims"""
        return [self.verify_claim(claim) for claim in claims]
    def calculate_smart_confidence(self, service_results: Dict, claim_text: str) -> Dict:
    
     factors = {
        'base_confidence': 0.0,
        'source_reliability': 0.0,
        'evidence_quality': 0.0,
        'source_agreement': 0.0,
        'claim_type_factor': 0.0,
        'temporal_relevance': 0.0
     }
    
    # Factor 1: Base confidence from services
     confidences = []
     for service_name, result in service_results.items():
        if 'confidence' in result:
            # Weight different services differently
            weights = {
                'google_factcheck': 1.2,  # FactCheck is most reliable
                'reliable_news': 1.1,      # BBC/Reuters are very reliable
                'wikipedia': 1.0,          # Wikipedia is good
                'newsapi': 0.9,            # General news
                'web_scraper': 0.8         # Web scraping is least reliable
            }
            weight = weights.get(service_name, 0.7)
            confidences.append(result['confidence'] * weight)
    
     if confidences:
        factors['base_confidence'] = sum(confidences) / len(confidences)
    
    # Factor 2: Source reliability
     reliable_sources = ['google_factcheck', 'reliable_news', 'wikipedia']
     reliable_count = sum(1 for s in reliable_sources if s in service_results)
     factors['source_reliability'] = reliable_count * 0.15
    
    # Factor 3: Evidence quality
     total_evidence = 0
     for result in service_results.values():
        if 'evidence' in result and result['evidence']:
            total_evidence += len(result['evidence'])
        elif 'supporting_articles' in result and result['supporting_articles']:
            total_evidence += len(result['supporting_articles'])
    
     factors['evidence_quality'] = min(0.25, total_evidence * 0.05)
    
    # Factor 4: Source agreement
     verified_count = sum(1 for r in service_results.values() if r.get('verified', False))
     total_services = len(service_results)
     if total_services > 0:
        agreement_ratio = verified_count / total_services
        factors['source_agreement'] = agreement_ratio * 0.2
    
    # Factor 5: Claim type factor
     claim_type = self.classify_claim(claim_text)['type']
     type_factors = {
        'scientific': 0.15,    # Scientific facts are verifiable
        'historical': 0.10,    # Historical facts are stable
        'political': 0.05,     # Political claims often disputed
        'breaking_news': -0.1, # Breaking news less certain
        'general': 0.0
     }
     factors['claim_type_factor'] = type_factors.get(claim_type, 0.0)
    
    # Factor 6: Temporal relevance (recent claims less certain)
     time_words = ['today', 'yesterday', 'this week', 'hours ago', 'just', 'recently']
     is_recent = any(word in claim_text.lower() for word in time_words)
     factors['temporal_relevance'] = -0.1 if is_recent else 0.05
    
    # Calculate final confidence
     final_confidence = sum(factors.values())
     final_confidence = max(0.0, min(1.0, final_confidence))  # Clamp to 0-1
    
    # Determine truth level
     truth_level = self._determine_truth_level_smart(final_confidence, factors)
    
     return {
        'confidence': final_confidence,
        'truth_level': truth_level,
        'factors': factors,
        'explanation': self._generate_confidence_explanation(factors)
     }

    def _determine_truth_level_smart(self, confidence: float, factors: Dict) -> str:
     """Smart truth level determination"""
     if confidence >= 0.8:
        return 'true'
     elif confidence >= 0.65:
        return 'probably_true'
     elif confidence >= 0.45:
        return 'mixed'
     elif confidence >= 0.25:
        return 'probably_false'
     else:
        return 'false'

    def _generate_confidence_explanation(self, factors: Dict) -> str:
     """Generate human-readable explanation"""
     parts = []
    
     if factors['source_reliability'] > 0.1:
        parts.append("High reliability sources")
    
     if factors['evidence_quality'] > 0.1:
        parts.append("Multiple evidence sources")
    
     if factors['source_agreement'] > 0.1:
        parts.append("Source consensus")
    
     if factors['claim_type_factor'] > 0:
        parts.append("Verifiable claim type")
    
     return ", ".join(parts) if parts else "Limited verification"

# Create global instance
smart_fact_verification_pipeline = SmartFactVerificationPipeline()