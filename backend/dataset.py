

import os
import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Tuple, Any
import json
from datetime import datetime
from pathlib import Path
import logging
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pickle
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LocalDatasetManager:
    """
    Manages dataset operations with local wel_fake_cleaned.csv file
    """
    
    def __init__(self, dataset_path: str = "wel_fake_cleaned.csv"):
        """
        Initialize Local Dataset Manager
        
        Args:
            dataset_path: Path to the wel_fake_cleaned.csv file
        """
        self.dataset_path = dataset_path
        self.dataset = None
        self.indexed_data = None
        self.tfidf_vectorizer = None
        self.tfidf_matrix = None
        self.cache_dir = "./data/cache"
        
        # Initialize cache directory
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Load or create metadata
        self.metadata = self._load_metadata()
        
        logger.info("Local Dataset Manager initialized")
    
    def load_dataset(self, force_reload: bool = False) -> pd.DataFrame:
        """
        Load the wel_fake_cleaned.csv dataset
        
        Args:
            force_reload: Force reload even if already loaded
            
        Returns:
            pandas DataFrame with the dataset
        """
        if self.dataset is not None and not force_reload:
            return self.dataset
        
        try:
            logger.info(f"Loading dataset from {self.dataset_path}")
            
            # Check if file exists
            if not os.path.exists(self.dataset_path):
                raise FileNotFoundError(f"Dataset file not found: {self.dataset_path}")
            
            # Load CSV with appropriate encoding and error handling
            self.dataset = pd.read_csv(
                self.dataset_path, 
                encoding='utf-8',
                on_bad_lines='skip',
                low_memory=False
            )
            
            logger.info(f"Dataset loaded successfully with {len(self.dataset)} records")
            
            # Update metadata
            self._update_metadata()
            
            # Preprocess dataset
            self._preprocess_dataset()
            
            # Build search index
            self._build_search_index()
            
            return self.dataset
            
        except Exception as e:
            logger.error(f"Failed to load dataset: {e}")
            raise
    
    def _preprocess_dataset(self) -> None:
        """Preprocess the dataset for better search and analysis"""
        if self.dataset is None:
            return
        
        logger.info("Preprocessing dataset...")
        
        # Create clean text column for search
        if 'text' in self.dataset.columns:
            self.dataset['clean_text'] = self.dataset['text'].fillna('').astype(str).apply(self._clean_text)
        
        # Create combined text field for better search
        text_columns = []
        if 'title' in self.dataset.columns:
            text_columns.append('title')
        if 'text' in self.dataset.columns:
            text_columns.append('text')
        if 'content' in self.dataset.columns:
            text_columns.append('content')
        
        if text_columns:
            # Combine text from multiple columns
            self.dataset['combined_text'] = ''
            for col in text_columns:
                self.dataset['combined_text'] += ' ' + self.dataset[col].fillna('').astype(str)
            
            # Clean combined text
            self.dataset['combined_text'] = self.dataset['combined_text'].apply(self._clean_text)
        
        # Extract metadata if available
        if 'label' in self.dataset.columns:
            # Ensure label is string type
            self.dataset['label'] = self.dataset['label'].fillna('unknown').astype(str)
        
        logger.info("Dataset preprocessing completed")
    
    def _clean_text(self, text: str) -> str:
        """Clean text for search and analysis"""
        if not isinstance(text, str):
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove URLs
        text = re.sub(r'https?://\S+|www\.\S+', '', text)
        
        # Remove special characters and extra whitespace
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def _build_search_index(self) -> None:
        """Build search index for fast text search"""
        if self.dataset is None or len(self.dataset) == 0:
            return
        
        logger.info("Building search index...")
        
        # Use combined text for indexing
        if 'combined_text' in self.dataset.columns:
            texts = self.dataset['combined_text'].tolist()
        elif 'clean_text' in self.dataset.columns:
            texts = self.dataset['clean_text'].tolist()
        else:
            texts = self.dataset.iloc[:, 0].fillna('').astype(str).tolist()
        
        # Initialize TF-IDF vectorizer
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words='english',
            ngram_range=(1, 2)
        )
        
        # Fit and transform texts
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(texts)
        
        # Create indexed data for quick lookup
        self.indexed_data = []
        for idx, row in self.dataset.iterrows():
            item = {
                'index': idx,
                'text': texts[idx] if idx < len(texts) else '',
                'label': row.get('label', 'unknown') if 'label' in row else 'unknown',
                'source': row.get('source', 'unknown') if 'source' in row else 'unknown',
                'title': row.get('title', '') if 'title' in row else '',
                'url': row.get('url', '') if 'url' in row else '',
                'date': row.get('date', '') if 'date' in row else '',
                'verification': row.get('verification', '') if 'verification' in row else ''
            }
            self.indexed_data.append(item)
        
        logger.info(f"Search index built for {len(self.indexed_data)} records")
    
    def search_similar_claims(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Search for similar claims in the dataset
        
        Args:
            query: Search query
            top_k: Number of top results to return
            
        Returns:
            List of similar claims with scores
        """
        if self.dataset is None:
            self.load_dataset()
        
        if self.tfidf_vectorizer is None or self.tfidf_matrix is None:
            self._build_search_index()
        
        # Clean query
        clean_query = self._clean_text(query)
        
        # Transform query to TF-IDF vector
        query_vector = self.tfidf_vectorizer.transform([clean_query])
        
        # Calculate cosine similarity
        similarities = cosine_similarity(query_vector, self.tfidf_matrix).flatten()
        
        # Get top K similar documents
        top_indices = similarities.argsort()[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            if idx < len(self.indexed_data):
                item = self.indexed_data[idx]
                results.append({
                    'similarity_score': float(similarities[idx]),
                    'text': item['text'][:500],  # Limit text length
                    'label': item['label'],
                    'source': item['source'],
                    'title': item['title'],
                    'match_reason': self._explain_match(query, item['text']),
                    'dataset_record': int(item['index'])
                })
        
        return results
    
    def _explain_match(self, query: str, text: str) -> str:
        """Generate explanation for why a match was found"""
        query_words = set(self._clean_text(query).split())
        text_words = set(self._clean_text(text).split())
        
        common_words = query_words.intersection(text_words)
        
        if len(common_words) > 0:
            return f"Common keywords: {', '.join(list(common_words)[:5])}"
        else:
            return "Semantic similarity match"
    
    def get_dataset_statistics(self) -> Dict:
        """
        Get comprehensive statistics for the dataset
        
        Returns:
            Dictionary with dataset statistics
        """
        if self.dataset is None:
            self.load_dataset()
        
        stats = {
            "total_records": len(self.dataset),
            "columns": list(self.dataset.columns),
            "missing_values": self.dataset.isnull().sum().to_dict(),
            "memory_usage_mb": self.dataset.memory_usage(deep=True).sum() / 1024**2,
            "sample_records": self.dataset.head(3).to_dict('records')
        }
        
        # Add label distribution if available
        if 'label' in self.dataset.columns:
            label_counts = self.dataset['label'].value_counts().to_dict()
            stats['label_distribution'] = label_counts
        
        # Add text length statistics
        if 'clean_text' in self.dataset.columns:
            text_lengths = self.dataset['clean_text'].str.len()
            stats['text_length_stats'] = {
                'min': int(text_lengths.min()),
                'max': int(text_lengths.max()),
                'mean': float(text_lengths.mean()),
                'median': float(text_lengths.median())
            }
        
        return stats
    
    def verify_claim_with_dataset(self, claim: str) -> Dict:
        """
        Verify a claim using the dataset
        
        Args:
            claim: Claim text to verify
            
        Returns:
            Dictionary with verification results
        """
        if self.dataset is None:
            self.load_dataset()
        
        logger.info(f"Verifying claim: {claim[:100]}...")
        
        # Search for similar claims
        similar_claims = self.search_similar_claims(claim, top_k=3)
        
        if not similar_claims:
            return {
                'verified': False,
                'confidence': 0.1,
                'evidence': [],
                'method': 'no_similar_claims_found',
                'explanation': 'No similar claims found in dataset'
            }
        
        # Analyze results
        true_count = 0
        false_count = 0
        mixed_count = 0
        total_similarity = 0
        
        evidence = []
        
        for result in similar_claims:
            label = result['label'].lower()
            similarity = result['similarity_score']
            
            total_similarity += similarity
            
            if 'true' in label or 'real' in label or 'fact' in label:
                true_count += 1
            elif 'false' in label or 'fake' in label or 'hoax' in label:
                false_count += 1
            else:
                mixed_count += 1
            
            # Add to evidence
            evidence.append({
                'text': result['text'],
                'similarity': similarity,
                'label': result['label'],
                'source': result['source'],
                'match_reason': result['match_reason']
            })
        
        # Calculate confidence based on matches
        if len(similar_claims) > 0:
            avg_similarity = total_similarity / len(similar_claims)
            
            if true_count > false_count and true_count > mixed_count:
                confidence = min(0.9, avg_similarity * 1.2)
                truth_level = 'true'
                explanation = f"Matched with {true_count} true claims (avg similarity: {avg_similarity:.2f})"
            elif false_count > true_count and false_count > mixed_count:
                confidence = min(0.9, avg_similarity * 1.1)
                truth_level = 'false'
                explanation = f"Matched with {false_count} false claims (avg similarity: {avg_similarity:.2f})"
            else:
                confidence = avg_similarity * 0.8
                truth_level = 'mixed'
                explanation = f"Mixed evidence found (true: {true_count}, false: {false_count}, mixed: {mixed_count})"
        else:
            confidence = 0.1
            truth_level = 'unverified'
            explanation = 'No significant matches found'
        
        # Adjust confidence based on number of matches
        match_boost = min(0.2, len(similar_claims) * 0.05)
        confidence = min(1.0, confidence + match_boost)
        
        return {
            'verified': confidence > 0.5,
            'confidence': confidence,
            'truth_level': truth_level,
            'evidence': evidence[:3],  # Top 3 evidence pieces
            'total_matches': len(similar_claims),
            'true_matches': true_count,
            'false_matches': false_count,
            'mixed_matches': mixed_count,
            'method': 'dataset_similarity_analysis',
            'explanation': explanation,
            'services_used': ['local_dataset_verification']
        }
    
    def batch_verify_claims(self, claims: List[str]) -> List[Dict]:
        """
        Verify multiple claims in batch
        
        Args:
            claims: List of claim texts to verify
            
        Returns:
            List of verification results
        """
        results = []
        for claim in claims:
            try:
                result = self.verify_claim_with_dataset(claim)
                results.append(result)
            except Exception as e:
                logger.error(f"Error verifying claim '{claim[:50]}...': {e}")
                results.append({
                    'verified': False,
                    'confidence': 0.1,
                    'truth_level': 'error',
                    'error': str(e)
                })
        
        return results
    
    def get_claim_categories(self) -> Dict:
        """
        Analyze and return claim categories from dataset
        
        Returns:
            Dictionary with claim categories and counts
        """
        if self.dataset is None:
            self.load_dataset()
        
        categories = {}
        
        # Analyze by keywords if no category column exists
        if 'label' in self.dataset.columns:
            # Use existing labels
            categories = self.dataset['label'].value_counts().to_dict()
        else:
            # Create categories based on text content
            keyword_categories = {
                'politics': ['president', 'government', 'election', 'party', 'minister'],
                'health': ['covid', 'vaccine', 'health', 'doctor', 'hospital', 'virus'],
                'science': ['research', 'study', 'scientists', 'discovery', 'technology'],
                'sports': ['match', 'game', 'team', 'player', 'championship'],
                'entertainment': ['movie', 'actor', 'film', 'celebrity', 'hollywood']
            }
            
            for category, keywords in keyword_categories.items():
                mask = self.dataset['combined_text'].str.contains('|'.join(keywords), case=False, na=False)
                categories[category] = int(mask.sum())
        
        return categories
    
    def _load_metadata(self) -> Dict:
        """Load dataset metadata from cache or create new"""
        metadata_path = os.path.join(self.cache_dir, "dataset_metadata.json")
        
        if os.path.exists(metadata_path):
            try:
                with open(metadata_path, 'r') as f:
                    return json.load(f)
            except:
                pass
        
        # Create new metadata
        return {
            "dataset_path": self.dataset_path,
            "last_loaded": None,
            "total_records": 0,
            "file_size": 0,
            "last_modified": None
        }
    
    def _update_metadata(self) -> None:
        """Update dataset metadata"""
        if self.dataset is None:
            return
        
        self.metadata = {
            "dataset_path": self.dataset_path,
            "last_loaded": datetime.now().isoformat(),
            "total_records": len(self.dataset),
            "file_size": os.path.getsize(self.dataset_path) if os.path.exists(self.dataset_path) else 0,
            "last_modified": datetime.fromtimestamp(os.path.getmtime(self.dataset_path)).isoformat() 
                            if os.path.exists(self.dataset_path) else None,
            "columns": list(self.dataset.columns),
            "dataset_hash": self._calculate_dataset_hash()
        }
        
        # Save metadata to cache
        metadata_path = os.path.join(self.cache_dir, "dataset_metadata.json")
        with open(metadata_path, 'w') as f:
            json.dump(self.metadata, f, indent=2)
    
    def _calculate_dataset_hash(self) -> str:
        """Calculate hash of dataset for change detection"""
        if not os.path.exists(self.dataset_path):
            return ""
        
        try:
            # Read first 1MB for hash calculation
            with open(self.dataset_path, 'rb') as f:
                content = f.read(1024 * 1024)  # 1MB
                return hashlib.md5(content).hexdigest()
        except:
            return ""
    
    def get_metadata(self) -> Dict:
        """Get dataset metadata"""
        return self.metadata.copy()
    
    def check_dataset_health(self) -> Dict:
        """
        Check dataset health and integrity
        
        Returns:
            Dictionary with health status
        """
        health_status = {
            "file_exists": os.path.exists(self.dataset_path),
            "file_size": os.path.getsize(self.dataset_path) if os.path.exists(self.dataset_path) else 0,
            "loaded_in_memory": self.dataset is not None,
            "records_in_memory": len(self.dataset) if self.dataset is not None else 0,
            "search_index_built": self.tfidf_vectorizer is not None,
            "cache_available": os.path.exists(self.cache_dir),
            "last_metadata_update": self.metadata.get("last_loaded", "never"),
            "dataset_hash": self.metadata.get("dataset_hash", "")
        }
        
        # Check if dataset needs reloading (if file changed)
        current_hash = self._calculate_dataset_hash()
        stored_hash = self.metadata.get("dataset_hash", "")
        health_status["dataset_changed"] = current_hash != stored_hash
        
        return health_status
    
    def clear_cache(self) -> None:
        """Clear all cached data"""
        try:
            import shutil
            if os.path.exists(self.cache_dir):
                shutil.rmtree(self.cache_dir)
            os.makedirs(self.cache_dir, exist_ok=True)
            logger.info("Cache cleared successfully")
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")


# Global instance for easy access
local_dataset_manager = LocalDatasetManager()


def initialize_dataset_manager(dataset_path: Optional[str] = None) -> LocalDatasetManager:
    """
    Initialize the dataset manager
    
    Args:
        dataset_path: Optional path to dataset file
        
    Returns:
        LocalDatasetManager instance
    """
    global local_dataset_manager
    
    if dataset_path:
        local_dataset_manager = LocalDatasetManager(dataset_path)
    
    return local_dataset_manager


def get_dataset_stats() -> Dict:
    """Get dataset statistics"""
    return local_dataset_manager.get_dataset_statistics()


def verify_claim(claim: str) -> Dict:
    """Verify a single claim using the dataset"""
    return local_dataset_manager.verify_claim_with_dataset(claim)


def batch_verify_claims(claims: List[str]) -> List[Dict]:
    """Verify multiple claims"""
    return local_dataset_manager.batch_verify_claims(claims)


def search_similar_claims(query: str, top_k: int = 5) -> List[Dict]:
    """Search for similar claims in the dataset"""
    return local_dataset_manager.search_similar_claims(query, top_k)


def get_dataset_health() -> Dict:
    """Get dataset health status"""
    return local_dataset_manager.check_dataset_health()


def get_metadata() -> Dict:
    """Get dataset metadata"""
    return local_dataset_manager.get_metadata()


def get_claim_categories() -> Dict:
    """Get claim categories from dataset"""
    return local_dataset_manager.get_claim_categories()


def reload_dataset(force: bool = False) -> pd.DataFrame:
    """Reload the dataset"""
    return local_dataset_manager.load_dataset(force_reload=force)


if __name__ == "__main__":
    # Test the dataset manager
    print("=" * 60)
    print("Local Dataset Integration Test")
    print("=" * 60)
    
    # Initialize with your dataset path
    dataset_path = "wel_fake_cleaned.csv"  # Change this to your actual path
    
    if not os.path.exists(dataset_path):
        print(f"\n❌ Dataset file not found: {dataset_path}")
        print("Please place wel_fake_cleaned.csv in the current directory or specify path.")
    else:
        # Initialize dataset manager
        manager = initialize_dataset_manager(dataset_path)
        
        # Load dataset
        print(f"\n📊 Loading dataset from: {dataset_path}")
        df = reload_dataset()
        
        # Get statistics
        print("\n📈 Dataset Statistics:")
        stats = get_dataset_stats()
        print(f"  Total records: {stats['total_records']:,}")
        print(f"  Columns: {', '.join(stats['columns'][:5])}...")
        
        if 'label_distribution' in stats:
            print(f"\n  Label Distribution:")
            for label, count in list(stats['label_distribution'].items())[:5]:
                print(f"    {label}: {count:,}")
        
        # Test claim verification
        test_claims = [
            "COVID-19 vaccines are safe and effective",
            "The earth is flat",
            "Pakistan won the 1992 Cricket World Cup"
        ]
        
        print("\n🔍 Testing Claim Verification:")
        for claim in test_claims:
            print(f"\n  Claim: {claim}")
            result = verify_claim(claim)
            print(f"    Truth Level: {result['truth_level']}")
            print(f"    Confidence: {result['confidence']:.1%}")
            print(f"    Matches found: {result['total_matches']}")
        
        # Get health status
        print("\n🏥 Dataset Health Status:")
        health = get_dataset_health()
        for key, value in health.items():
            if key not in ['dataset_hash']:  # Skip hash for cleaner display
                print(f"  {key}: {value}")
        
        # Get metadata
        print("\n📋 Dataset Metadata:")
        metadata = get_metadata()
        print(f"  Last loaded: {metadata.get('last_loaded', 'Never')}")
        print(f"  Total records: {metadata.get('total_records', 0):,}")
        print(f"  File size: {metadata.get('file_size', 0) / (1024*1024):.2f} MB")
    
    print("\n" + "=" * 60)
    print("✅ Dataset module is ready!")
    print("=" * 60)