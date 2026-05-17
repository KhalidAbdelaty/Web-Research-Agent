import os
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process
from tools import OlostepSearchTool, OlostepScrapeTool

load_dotenv()


def build_crew(topic: str) -> Crew:
    search_tool = OlostepSearchTool()
    scrape_tool = OlostepScrapeTool()

    researcher = Agent(
        role="Web Research Analyst",
        goal=(
            "Research topics using live web sources. Always search first to find "
            "relevant URLs, then read those pages to gather accurate, current information. "
            "Never answer from memory for current events or recent developments."
        ),
        backstory=(
            "You are a careful research analyst who reads primary sources before drawing "
            "conclusions. You cite every claim with a source URL and flag anything you "
            "cannot verify from what you have read."
        ),
        tools=[search_tool, scrape_tool],
        verbose=True,
        respect_context_window=True,
    )

    research_task = Task(
        description=(
            "Research the following topic using live web sources: {topic}\n\n"
            "You MUST follow these steps in order:\n"
            "- Use the 'Olostep Web Search' tool to find at least 5 relevant URLs.\n"
            "- Use the 'Olostep Page Reader' tool to read at least 3 of those URLs.\n"
            "- Write a structured research report based only on what you read.\n\n"
            "Do not answer from memory. Every claim must come from a page you actually read."
        ),
        expected_output=(
            "A structured research report with the following sections:\n"
            "- Summary: 2-3 sentence overview of the topic\n"
            "- Key Findings: bullet points of the most important facts\n"
            "- Risks or Limitations: any caveats or open questions\n"
            "- Sources: list of URLs you read, with titles\n\n"
            "Every finding must be traceable to a source URL."
        ),
        agent=researcher,
    )

    crew = Crew(
        agents=[researcher],
        tasks=[research_task],
        process=Process.sequential,
        verbose=True,
    )

    return crew


if __name__ == "__main__":
    topic = "What are the latest Olostep API features for AI agents in 2026?"

    print(f"\nResearching: {topic}\n")
    print("=" * 60)

    crew = build_crew(topic)
    result = crew.kickoff(inputs={"topic": topic})

    print("\n" + "=" * 60)
    print("RESEARCH REPORT")
    print("=" * 60)
    print(result.raw)
