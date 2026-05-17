import os
from typing import Type
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from olostep import Olostep

MAX_RESULTS = 10


class SearchInput(BaseModel):
    query: str = Field(..., description="The natural-language search query to find relevant web sources.")


class OlostepSearchTool(BaseTool):
    name: str = "Olostep Web Search"
    description: str = (
        "Search the live web with a natural-language query and return deduplicated links "
        "with titles and descriptions. Use this first to discover relevant source URLs "
        "before reading any page content. Each search costs 5 credits."
    )
    args_schema: Type[BaseModel] = SearchInput

    def _run(self, query: str) -> str:
        api_key = os.environ.get("OLOSTEP_API_KEY")
        if not api_key:
            return "Error: OLOSTEP_API_KEY is not set in environment variables."

        try:
            client = Olostep(api_key=api_key)
            result = client.searches.create(query=query, limit=MAX_RESULTS)

            links = result.links or []
            if not links:
                return f"No results found for query: {query}"

            lines = [f"Search results for: {query}\n"]
            for i, link in enumerate(links, 1):
                lines.append(f"{i}. {link.get('title', 'No title')}")
                lines.append(f"   URL: {link.get('url', '')}")
                lines.append(f"   {link.get('description', '')}")
                lines.append("")

            return "\n".join(lines)

        except Exception as e:
            return f"Search failed: {str(e)}"
