import spacy
import re
import numpy as np
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import logging

logger = logging.getLogger(__name__)

class EnhancedNLPProcessor:
    def __init__(self):
        """Initialize NLP models"""
        logger.info("Loading NLP models...")
        
        # Load spaCy models
        try:
            self.nlp_sm = spacy.load("en_core_web_sm")
            self.nlp_md = spacy.load("en_core_web_md")
            logger.info("spaCy models loaded successfully")
        except Exception as e:
            logger.warning(f"Could not load spaCy models: {e}. Using basic NLTK.")
            self.nlp_sm = None
            self.nlp_md = None
        
        # Load Sentence Transformer for semantic similarity
        try:
            self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Sentence Transformer loaded successfully")
        except Exception as e:
            logger.warning(f"Could not load Sentence Transformer: {e}")
            self.sentence_model = None
        
        # Factual claim indicators
        self.factual_indicators = [
            # Verb-based indicators
            r'\b(is|are|was|were|has|have|had|contains|shows|proves|demonstrates|indicates|suggests)\b',
            r'\b(according to|based on|research shows|studies show|data shows|reports indicate)\b',
            r'\b(proven|confirmed|verified|established|documented|recorded)\b',
            
            # Number-based indicators
            r'\b(\d+\.?\d*)\s*(percent|percentage|%)\b',
            r'\b(\d{4})\b',  # Years
            r'\b(\d+\.?\d*)\s*(million|billion|thousand|trillion)\b',
            r'\b(over|under|more than|less than|approximately|about|around)\s+\d+\b',
            
            # Comparative indicators
            r'\b(higher than|lower than|greater than|less than|increased by|decreased by)\b',
            r'\b(the majority|the minority|most|few|many|some|several)\b',
            
            # Source indicators
            r'\b(study|research|survey|poll|experiment|analysis|report)\b',
            r'\b(scientists|researchers|experts|doctors|professors|authorities)\b',
            
            # Statistical indicators
            r'\b(statistically significant|correlation|causation|probability|likely|unlikely)\b',
            r'\b(average|mean|median|mode|standard deviation|variance)\b'
        ]
        
        # Non-factual indicators (to filter out)
        self.non_factual_indicators = [
            r'\b(I|we|you|he|she|they)\s+(think|believe|feel|guess|suppose|imagine)\b',
            r'\b(in my opinion|I think|I believe|in my view)\b',
            r'\b(should|would|could|might|may|can)\b',
            r'\b(beautiful|ugly|good|bad|wonderful|terrible)\b',  # Subjective adjectives
            r'\b(!|\?)\s*$',  # Exclamations or questions
            r'^please\b', r'^thank you\b', r'^hello\b', r'^hi\b'  # Greetings
        ]
        
        # Claim categories
        self.claim_categories = {
            'statistical': ['percent', 'percentage', 'million', 'billion', 'statistically'],
            'temporal': ['year', 'years', 'month', 'day', 'date', 'since', 'until'],
            'comparative': ['higher', 'lower', 'more', 'less', 'than', 'compared'],
            'causal': ['cause', 'effect', 'because', 'due to', 'leads to'],
            'definitive': ['always', 'never', 'every', 'all', 'none', 'certainly'],
        }
        
        logger.info("EnhancedNLPProcessor initialized")

    def clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?;:\-\'"]', ' ', text)
        # Remove multiple consecutive punctuation
        text = re.sub(r'([.,!?])\1+', r'\1', text)
        return text.strip()

    def extract_sentences(self, text: str) -> List[str]:
        """Extract sentences from text using spaCy or fallback"""
        if self.nlp_sm:
            doc = self.nlp_sm(text)
            sentences = [sent.text.strip() for sent in doc.sents if len(sent.text.strip()) > 10]
        else:
            # Fallback to basic sentence splitting
            sentences = re.split(r'[.!?]+', text)
            sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
        
        return sentences

    def analyze_sentence(self, sentence: str) -> Dict[str, Any]:
        """Analyze a single sentence for factual content"""
        analysis = {
            'sentence': sentence,
            'is_factual': False,
            'confidence': 0.0,
            'indicators': [],
            'category': None,
            'entities': [],
            'has_numbers': False,
            'length_score': 0.0
        }
        
        # Basic checks
        sentence_lower = sentence.lower()
        words = sentence_lower.split()
        
        # Length score (longer sentences often contain more information)
        analysis['length_score'] = min(len(words) / 20, 1.0)  # Normalize to 0-1
        
        # Check for numbers
        if re.search(r'\d+', sentence):
            analysis['has_numbers'] = True
            analysis['confidence'] += 0.2
        
        # Check for factual indicators
        found_indicators = []
        for pattern in self.factual_indicators:
            if re.search(pattern, sentence_lower):
                found_indicators.append(pattern)
        
        # Check for non-factual indicators (reduce confidence)
        non_factual_count = 0
        for pattern in self.non_factual_indicators:
            if re.search(pattern, sentence_lower):
                non_factual_count += 1
        
        # Calculate confidence
        indicator_score = min(len(found_indicators) * 0.15, 0.45)  # Max 0.45 from indicators
        analysis['confidence'] += indicator_score + analysis['length_score']
        
        # Penalize for non-factual indicators
        if non_factual_count > 0:
            analysis['confidence'] -= min(non_factual_count * 0.1, 0.3)
        
        # Determine if factual
        analysis['is_factual'] = analysis['confidence'] >= 0.4
        analysis['indicators'] = found_indicators
        
        # Categorize claim
        for category, keywords in self.claim_categories.items():
            if any(keyword in sentence_lower for keyword in keywords):
                analysis['category'] = category
                break
        
        # Extract named entities if spaCy is available
        if self.nlp_sm and analysis['is_factual']:
            doc = self.nlp_sm(sentence)
            entities = []
            for ent in doc.ents:
                if ent.label_ in ['PERSON', 'ORG', 'GPE', 'DATE', 'CARDINAL', 'PERCENT']:
                    entities.append({
                        'text': ent.text,
                        'label': ent.label_,
                        'start': ent.start_char,
                        'end': ent.end_char
                    })
            analysis['entities'] = entities
        
        return analysis

    def semantic_clustering(self, sentences: List[str]) -> List[List[str]]:
        """Group similar sentences using semantic similarity"""
        if not self.sentence_model or len(sentences) < 2:
            return [[s] for s in sentences]  # Return each sentence in its own cluster
        
        try:
            # Get embeddings
            embeddings = self.sentence_model.encode(sentences)
            
            # Calculate similarity matrix
            similarity_matrix = cosine_similarity(embeddings)
            
            # Simple clustering: group sentences with similarity > 0.7
            clusters = []
            used_indices = set()
            
            for i in range(len(sentences)):
                if i in used_indices:
                    continue
                
                cluster = [sentences[i]]
                used_indices.add(i)
                
                for j in range(i + 1, len(sentences)):
                    if j not in used_indices and similarity_matrix[i][j] > 0.7:
                        cluster.append(sentences[j])
                        used_indices.add(j)
                
                clusters.append(cluster)
            
            return clusters
            
        except Exception as e:
            logger.error(f"Error in semantic clustering: {e}")
            return [[s] for s in sentences]

    def extract_key_claims(self, clusters: List[List[str]]) -> List[Dict[str, Any]]:
        """Extract key claims from sentence clusters"""
        claims = []
        
        for cluster_idx, cluster in enumerate(clusters):
            if not cluster:
                continue
            
            # Analyze all sentences in cluster
            analyzed_sentences = [self.analyze_sentence(s) for s in cluster]
            
            # Find the most factual sentence in cluster
            factual_sentences = [s for s in analyzed_sentences if s['is_factual']]
            
            if not factual_sentences:
                continue
            
            # Select the most confident sentence
            best_sentence = max(factual_sentences, key=lambda x: x['confidence'])
            
            # Get context from other sentences in cluster
            context_sentences = []
            for s in cluster:
                if s != best_sentence['sentence'] and len(s) > 20:
                    context_sentences.append(s)
            
            # Prepare claim data
            claim_data = {
                'text': best_sentence['sentence'],
                'confidence': best_sentence['confidence'],
                'category': best_sentence['category'],
                'entities': best_sentence['entities'],
                'has_numbers': best_sentence['has_numbers'],
                'indicators_found': best_sentence['indicators'],
                'context': ' '.join(context_sentences[:2]) if context_sentences else None,
                'cluster_id': cluster_idx,
                'cluster_size': len(cluster)
            }
            
            claims.append(claim_data)
        
        return claims

    def process_text(self, text: str, max_claims: int = 10) -> List[Dict[str, Any]]:
        """Main text processing pipeline with enhanced NLP"""
        try:
            logger.info(f"Processing text of length: {len(text)}")
            
            # Clean text
            cleaned_text = self.clean_text(text)
            
            # Extract sentences
            sentences = self.extract_sentences(cleaned_text)
            logger.info(f"Extracted {len(sentences)} sentences")
            
            if not sentences:
                logger.warning("No sentences extracted from text")
                return []
            
            # Group similar sentences
            clusters = self.semantic_clustering(sentences)
            logger.info(f"Created {len(clusters)} sentence clusters")
            
            # Extract key claims from clusters
            raw_claims = self.extract_key_claims(clusters)
            logger.info(f"Extracted {len(raw_claims)} raw claims")
            
            # Filter and rank claims
            filtered_claims = [
                claim for claim in raw_claims 
                if claim['confidence'] >= 0.4 and len(claim['text']) >= 20
            ]
            
            # Sort by confidence and limit
            sorted_claims = sorted(filtered_claims, key=lambda x: x['confidence'], reverse=True)
            final_claims = sorted_claims[:max_claims]
            
            # Format for database storage
            formatted_claims = []
            for claim in final_claims:
                formatted_claims.append({
                    'text': claim['text'],
                    'confidence': claim['confidence'],
                    'context': claim['context'],
                    'metadata': {
                        'category': claim['category'],
                        'entities': claim['entities'],
                        'has_numbers': claim['has_numbers'],
                        'indicators': claim['indicators_found'],
                        'cluster_info': {
                            'id': claim['cluster_id'],
                            'size': claim['cluster_size']
                        }
                    }
                })
            
            logger.info(f"Returning {len(formatted_claims)} final claims")
            return formatted_claims
            
        except Exception as e:
            logger.error(f"Error in enhanced text processing: {e}", exc_info=True)
            return []

# Create global instance
enhanced_processor = EnhancedNLPProcessor()