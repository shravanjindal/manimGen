"""
Tools for the Manim Animation Generator agents.

This module provides web search and other utility tools for the agent pipeline.
"""

import os
import json
from typing import List, Dict, Any, Optional
from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from langchain_community.tools import DuckDuckGoSearchRun
from .models import SearchResult


class WebSearchTool:
    """
    Unified web search tool that can use either Tavily or DuckDuckGo.
    """
    
    def __init__(self, use_tavily: bool = True, max_results: int = 5):
        """
        Initialize the web search tool.
        
        Args:
            use_tavily: Whether to use Tavily (True) or DuckDuckGo (False)
            max_results: Maximum number of search results to return
        """
        self.use_tavily = use_tavily
        self.max_results = max_results
        self.tavily_api_key = os.getenv("TAVILY_API_KEY")
        
        if use_tavily and not self.tavily_api_key:
            raise ValueError("TAVILY_API_KEY environment variable is required for Tavily search")
        
        self._setup_search_engine()
    
    def _setup_search_engine(self):
        """Setup the search engine based on configuration."""
        if self.use_tavily:
            self.search_engine = TavilySearch(
                max_results=self.max_results,
                search_depth="advanced",  # Use advanced search for better results
                include_answer=True,
                include_raw_content=False,
                include_images=False
            )
        else:
            self.search_engine = DuckDuckGoSearchRun()
    
    def search(self, query: str) -> List[SearchResult]:
        """
        Perform a web search and return structured results.
        
        Args:
            query: Search query string
            
        Returns:
            List of SearchResult objects
        """
        try:
            if self.use_tavily:
                return self._search_with_tavily(query)
            else:
                return self._search_with_duckduckgo(query)
        except Exception as e:
            print(f"Search error: {e}")
            return []
    
    def _search_with_tavily(self, query: str) -> List[SearchResult]:
        """Search using Tavily and convert to structured results."""
        try:
            results = self.search_engine.invoke({"query": query})
            
            search_results = []
            if isinstance(results, dict) and "results" in results:
                for result in results["results"][:self.max_results]:
                    search_result = SearchResult(
                        title=result.get("title", ""),
                        url=result.get("url", ""),
                        content=result.get("content", ""),
                        relevance_score=result.get("score", 0.0)
                    )
                    search_results.append(search_result)
            
            return search_results
            
        except Exception as e:
            print(f"Tavily search error: {e}")
            return []
    
    def _search_with_duckduckgo(self, query: str) -> List[SearchResult]:
        """Search using DuckDuckGo and convert to structured results."""
        try:
            results = self.search_engine.invoke(query)
            
            # DuckDuckGo returns text, we need to parse it
            # This is a simplified parsing - in production you might want more sophisticated parsing
            search_results = []
            if results:
                # For DuckDuckGo, we'll create a single result with the summary
                search_result = SearchResult(
                    title="DuckDuckGo Search Results",
                    url="https://duckduckgo.com",
                    content=results[:1000],  # Limit content length
                    relevance_score=0.8
                )
                search_results.append(search_result)
            
            return search_results
            
        except Exception as e:
            print(f"DuckDuckGo search error: {e}")
            return []


# Tool functions for LangGraph integration
@tool
def web_search(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """
    Perform a web search and return results.
    
    Args:
        query: Search query string
        max_results: Maximum number of results to return
        
    Returns:
        List of search results as dictionaries
    """
    search_tool = WebSearchTool(use_tavily=True, max_results=max_results)
    results = search_tool.search(query)
    
    # Convert to dict for JSON serialization
    return [result.model_dump() for result in results]


@tool  
def research_topic(topic: str, focus_areas: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Comprehensive research on a topic using multiple search queries.
    
    Args:
        topic: Main topic to research
        focus_areas: Specific areas to focus on (optional)
        
    Returns:
        Comprehensive research results
    """
    search_tool = WebSearchTool(use_tavily=True, max_results=3)
    
    # Generate multiple search queries
    queries = [
        f"{topic} explanation",
        f"{topic} tutorial",
        f"how to understand {topic}",
        f"{topic} examples"
    ]
    
    if focus_areas:
        for area in focus_areas:
            queries.append(f"{topic} {area}")
    
    all_results = []
    for query in queries[:4]:  # Limit to 4 queries to avoid rate limits
        results = search_tool.search(query)
        all_results.extend(results)
    
    # Remove duplicates based on URL
    unique_results = {}
    for result in all_results:
        if result.url not in unique_results:
            unique_results[result.url] = result
    
    return {
        "topic": topic,
        "total_results": len(unique_results),
        "results": [result.model_dump() for result in unique_results.values()],
        "queries_used": queries[:4]
    }


# Video processing tools (for future use)
@tool
def combine_videos(video_paths: List[str], output_path: str) -> Dict[str, Any]:
    """
    Combine multiple video files into a single video.
    
    Args:
        video_paths: List of paths to video files to combine
        output_path: Path for the output combined video
        
    Returns:
        Result of the video combination operation
    """
    try:
        # This would use ffmpeg or similar tool to combine videos
        # For now, this is a placeholder
        return {
            "success": True,
            "output_path": output_path,
            "input_videos": video_paths,
            "message": "Video combination not yet implemented"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to combine videos"
        }


# Configuration helper
def setup_search_tools(tavily_api_key: Optional[str] = None) -> Dict[str, Any]:
    """
    Setup and validate search tools configuration.
    
    Args:
        tavily_api_key: Tavily API key (optional, can use env var)
        
    Returns:
        Configuration status
    """
    if tavily_api_key:
        os.environ["TAVILY_API_KEY"] = tavily_api_key
    
    tavily_available = bool(os.getenv("TAVILY_API_KEY"))
    
    return {
        "tavily_available": tavily_available,
        "duckduckgo_available": True,  # Always available
        "recommended_engine": "tavily" if tavily_available else "duckduckgo"
    } 