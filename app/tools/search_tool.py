"""
Wraps the Tavily API so agents can search the web.
"""
from tavily import TavilyClient
from app.config import settings

_client = TavilyClient(api_key=settings.TAVILY_API_KEY)


def web_search(query: str, max_results: int = 5) -> dict:
    """
    Runs a web search and returns a simplified dict:
    {
        "answer": "short synthesized answer",
        "results": [{"title": ..., "url": ..., "content": ...}, ...]
    }
    """
    response = _client.search(
        query=query,
        max_results=max_results,
        include_answer=True,
    )
    results = [
        {
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "content": r.get("content", ""),
        }
        for r in response.get("results", [])
    ]
    return {
        "answer": response.get("answer", ""),
        "results": results,
    }
