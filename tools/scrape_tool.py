import os
from typing import Type
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from olostep import Olostep

MAX_CHARS = 8000


class ScrapeInput(BaseModel):
    url: str = Field(..., description="The full URL of the web page to read and extract content from.")


class OlostepScrapeTool(BaseTool):
    name: str = "Olostep Page Reader"
    description: str = (
        "Read a specific web page by URL and return its content as clean Markdown. "
        "Use this after finding relevant URLs with the search tool. "
        "Returns the HTTP status code and Markdown content. "
        "Each scrape costs 1 credit."
    )
    args_schema: Type[BaseModel] = ScrapeInput

    def _run(self, url: str) -> str:
        api_key = os.environ.get("OLOSTEP_API_KEY")
        if not api_key:
            return "Error: OLOSTEP_API_KEY is not set in environment variables."

        try:
            client = Olostep(api_key=api_key)
            result = client.scrapes.create(
                url_to_scrape=url,
                formats=["markdown"],
                wait_before_scraping=1000,
            )

            # page_metadata is a plain dict; status_code is always present
            meta = result.page_metadata or {}
            status_code = meta.get("status_code")

            if status_code and status_code >= 400:
                return f"Error reading page (HTTP {status_code}): {url}"

            markdown = result.markdown_content or ""
            if not markdown.strip():
                return (
                    f"No content extracted from {url}. "
                    "The page may use client-side rendering or block scraping."
                )

            if len(markdown) > MAX_CHARS:
                markdown = markdown[:MAX_CHARS] + "\n\n[Content truncated for context window]"

            header = f"Source: {url}\nStatus: {status_code}\n\n"
            return header + markdown

        except Exception as e:
            return f"Scrape failed for {url}: {str(e)}"
