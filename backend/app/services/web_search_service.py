import logging
from typing import List
from duckduckgo_search import DDGS
from tavily import TavilyClient
import os

logger = logging.getLogger(__name__)

class WebSearchService:
    def __init__(self):
        # Tavily is best for context, get a free key at https://tavily.com/
        self.tavily_api_key = os.getenv("TAVILY_API_KEY")
        if self.tavily_api_key:
            self.tavily = TavilyClient(api_key=self.tavily_api_key)
        else:
            self.tavily = None
            logger.warning("⚠️ Tavily API key not found. Falling back to DuckDuckGo (Slower but Free).")

    def search_evidence(self, query: str, max_results: int = 5) -> List[str]:
        """Search the web for evidence to support/refute the query"""
        evidence_texts = []
        
        # 1. Try Tavily first (High Accuracy)
        if self.tavily:
            try:
                logger.info(f"🔍 Searching Tavily for: {query}")
                response = self.tavily.search(query=query, search_depth="basic", max_results=max_results)
                for result in response.get('results', []):
                    # Combine title and content for better context
                    text = f"{result['title']}: {result['content']}"
                    evidence_texts.append(text)
                return evidence_texts
            except Exception as e:
                logger.error(f"❌ Tavily search failed: {e}")
        
        # 2. Fallback to DuckDuckGo (Free)
        try:
            logger.info(f"🔍 Searching DuckDuckGo for: {query}")
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
                for r in results:
                    text = f"{r['title']}: {r['body']}"
                    evidence_texts.append(text)
        except Exception as e:
            logger.error(f"❌ DuckDuckGo search failed: {e}")
            
        return evidence_texts

web_search_service = WebSearchService()