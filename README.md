# Live Web Research Agent: CrewAI + Olostep

Source code for the article **"Build a Live Web Research Agent With CrewAI and Olostep"**.

This project builds a research agent that searches the live web, reads pages as clean Markdown, and returns source-grounded research reports. An optional monitor example shows how to track page changes on a schedule.

## What Is in This Repo

```
repo/
├── main.py              — Run the full research agent (CLI)
├── demo.py              — Streamlit UI showing the full workflow
├── monitor_example.py   — Create, list, and delete an Olostep monitor
├── tools/
│   ├── search_tool.py   — CrewAI tool wrapping Olostep /searches
│   └── scrape_tool.py   — CrewAI tool wrapping Olostep /scrapes
├── requirements.txt
├── .env.example
└── .gitignore
```

## Requirements

- Python 3.11, 3.12, or 3.13 (olostep SDK requires 3.11+; crewai does not yet support Python 3.14)
- An [Olostep API key](https://www.olostep.com) — the free tier includes 500 requests
- An OpenAI API key (or another LLM provider supported by CrewAI via LiteLLM)

## Setup

```bash
# Clone or download this folder
cd repo

# Create and activate a virtual environment (Python 3.10-3.13)
python -m venv .venv
source .venv/bin/activate      # Linux/macOS
.venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY and OLOSTEP_API_KEY
```

## Run the Streamlit Demo

```bash
streamlit run demo.py
```

Opens a browser UI at `http://localhost:8501`. Enter a research topic, click **Run Research**, and watch the three-step workflow: search, read pages, write report.

## Run the CLI Agent

```bash
python main.py
```

The agent will:
1. Search the live web for sources using Olostep `/searches`
2. Read selected pages as clean Markdown using Olostep `/scrapes`
3. Return a structured report with key findings and source URLs

To change the research topic, edit the `topic` variable at the bottom of `main.py`.

## Run the Monitor Example

```bash
python monitor_example.py
```

This creates a monitor that watches a page on a schedule and sends alerts when content changes. The example cleans up after itself by deleting the test monitor.

Before running, update the `email` field in `monitor_example.py` to your own address.

## How the Tools Work

### OlostepSearchTool

Sends a natural-language query to `POST /v1/searches` and returns a formatted list of deduplicated links with titles and descriptions. Each search costs 5 credits.

### OlostepScrapeTool

Sends a URL to `POST /v1/scrapes` and returns the page as clean Markdown. Empty content and HTTP errors are handled gracefully. Long pages are trimmed before being passed to the LLM. Each scrape costs 1 credit.

## Important Notes

- Store API keys in `.env` — never commit them to version control
- The agent is single-threaded by default. For production use, consider async tools and CrewAI's `max_rpm` setting
- Monitor runs capture a full page snapshot by default. To receive only changes, express that explicitly in the `query` field
- The Olostep `/agents` endpoint is available to select customers only — contact Olostep to request access

## Pricing Reference

| Action | Credits |
|---|---|
| One search (`/searches`) | 5 |
| One page scrape (`/scrapes`) | 1 |
| LLM extraction (`llm_extract`) | 20 |
| Free trial | 500 requests |

See [olostep.com/pricing](https://www.olostep.com/pricing) for current plan details.
