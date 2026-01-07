import requests
import logging
from typing import Dict, List, Optional
from SPARQLWrapper import SPARQLWrapper, JSON
import re
from datetime import datetime, timedelta  # ✅ CORRECT

logger = logging.getLogger(__name__)

class WikidataService:
    """Service for querying structured data from Wikidata"""
    
    def __init__(self):
        # Correct way to set a descriptive User-Agent
        user_agent = "AIFactCheckBot/1.0 (https://example.com; contact@example.com)"
        
        # Initialize SPARQLWrapper with the agent parameter[citation:5]
        self.sparql = SPARQLWrapper(
            "https://query.wikidata.org/sparql",
            agent=user_agent  # Pass user agent at initialization[citation:1][citation:5]
        )
        self.sparql.setReturnFormat(JSON)
        
        # Also set up your requests session with the same headers
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': user_agent,
            'Accept': 'application/json',
        })
        self.cache = {}
        self.cache_duration = timedelta(hours=6)  # or whatever duration you want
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
        logger.info(f"✅ WikidataService initialized with User-Agent")
        
    def extract_entities(self, claim: str) -> List[str]:
        """Extract potential Wikidata entities from claim"""
        # Simple NER - in production use spaCy or similar
        patterns = [
            r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b',  # Proper nouns
            r'\b\d{4}\b',  # Years
            r'\bWorld Cup\b', r'\bCricket\b', r'\bChampionship\b'  # Events
        ]
        
        entities = []
        for pattern in patterns:
            matches = re.findall(pattern, claim)
            entities.extend(matches)
        
        return list(set(entities))
    
    def search_entity_id(self, entity_name: str) -> Optional[str]:
     """Search for Wikidata ID by entity name - IMPROVED VERSION"""
    # First, try exact match
     query = f"""
     SELECT ?item WHERE {{
      ?item rdfs:label "{entity_name}"@en.
     }}
     LIMIT 1
    """
    
     try:
        self.sparql.setQuery(query)
        results = self.sparql.query().convert()
        
        if results['results']['bindings']:
            item_uri = results['results']['bindings'][0]['item']['value']
            return item_uri.split('/')[-1]  # Extract Q-id
        
        # If no exact match, try broader search
        query2 = f"""
        SELECT ?item WHERE {{
          ?item rdfs:label ?label.
          FILTER(CONTAINS(LCASE(?label), "{entity_name.lower()}")).
        }}
        LIMIT 1
        """
        
        self.sparql.setQuery(query2)
        results = self.sparql.query().convert()
        
        if results['results']['bindings']:
            item_uri = results['results']['bindings'][0]['item']['value']
            return item_uri.split('/')[-1]
            
     except Exception as e:
        logger.error(f"Error searching entity '{entity_name}': {e}")
    
     return None

    def get_winner_info(self, tournament_id: str):
     """Get winner information for a tournament"""
     query = f"""
     SELECT ?winner ?winnerLabel WHERE {{
      wd:{tournament_id} wdt:P1346 ?winner.
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
     }}
     """
    
     try:
        self.sparql.setQuery(query)
        results = self.sparql.query().convert()
        
        winners = []
        for result in results['results']['bindings']:
            winners.append({
                'id': result['winner']['value'].split('/')[-1],
                'name': result['winnerLabel']['value']
            })
        return winners
     except Exception as e:
        logger.error(f"Error querying winner: {e}")
        return []
    
    def verify_claim(self, claim_text: str) -> Dict[str, any]:
        """Verify a claim using Wikidata"""
        logger.info(f"Verifying claim with Wikidata: {claim_text}")
        
        # Extract entities
        entities = self.extract_entities(claim_text)
        
        if not entities:
            return {
                'verified': False,
                'confidence': 0.1,
                'method': 'wikidata_no_entities'
            }
        
        # Try to find entity IDs
        entity_facts = {}
        for entity in entities[:3]:  # Limit to 3 main entities
            entity_id = self.search_entity_id(entity)
            if entity_id:
                facts = self.query_fact(entity_id)
                entity_facts[entity] = {
                    'id': entity_id,
                    'facts': facts
                }
        
        # Simple fact matching (enhance this with NLP)
        claim_lower = claim_text.lower()
        evidence = []
        confidence = 0.0
        
        for entity, data in entity_facts.items():
            for fact in data['facts']:
                fact_text = f"{fact.get('propertyLabel', '')} {fact.get('valueLabel', '')}".lower()
                
                # Check for matches
                if any(word in claim_lower for word in fact_text.split()[:5]):
                    evidence.append({
                        'entity': entity,
                        'fact': fact_text,
                        'source': f"Wikidata ({data['id']})"
                    })
                    confidence += 0.3
        
        confidence = min(confidence, 1.0)
        
        return {
            'verified': len(evidence) > 0,
            'confidence': confidence,
            'evidence': evidence,
            'method': 'wikidata_verification',
            'entities_found': list(entity_facts.keys())
        }

wikidata_service = WikidataService()