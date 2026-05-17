import os
import json
import warnings
import requests
import streamlit as st
from dotenv import load_dotenv
from olostep import Olostep
from openai import OpenAI

warnings.filterwarnings("ignore")
load_dotenv()

OLOSTEP_KEY = os.environ.get("OLOSTEP_API_KEY", "")
OPENAI_KEY = os.environ.get("OPENAI_API_KEY", "")
MAX_SEARCH_RESULTS = 5
PAGES_TO_READ = 3
MAX_CHARS = 6000


# --- Olostep helpers ---

def search_web(query: str) -> list:
    headers = {
        "Authorization": f"Bearer {OLOSTEP_KEY}",
        "Content-Type": "application/json",
    }
    resp = requests.post(
        "https://api.olostep.com/v1/searches",
        headers=headers,
        json={"query": query, "limit": MAX_SEARCH_RESULTS},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("result", {}).get("links", [])


def read_page(url: str) -> dict:
    client = Olostep(api_key=OLOSTEP_KEY)
    result = client.scrapes.create(
        url_to_scrape=url,
        formats=["markdown"],
        wait_before_scraping=1000,
    )
    meta = result.page_metadata or {}
    status_code = meta.get("status_code", 200)
    md = result.markdown_content or ""
    if len(md) > MAX_CHARS:
        md = md[:MAX_CHARS] + "\n\n[Content trimmed for context window]"
    return {"url": url, "status": status_code, "content": md}


def generate_report(topic: str, pages: list) -> str:
    client = OpenAI(api_key=OPENAI_KEY)
    sources_block = "\n\n---\n\n".join(
        f"Source: {p['url']}\n\n{p['content']}" for p in pages if p["content"].strip()
    )
    prompt = (
        f"You are a careful research analyst. "
        f"Using only the sources below, write a structured report about: {topic}\n\n"
        "Format your response with these exact sections:\n\n"
        "## Summary\n"
        "2-3 sentences.\n\n"
        "## Key Findings\n"
        "Bullet points of the most important facts.\n\n"
        "## Risks or Limitations\n"
        "Bullet points of caveats or open questions.\n\n"
        "## Sources\n"
        "List each source URL on its own line.\n\n"
        "Do not add any information not present in the sources.\n\n"
        f"SOURCES:\n{sources_block}"
    )
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=800,
    )
    return response.choices[0].message.content.strip()


# --- UI helpers ---

def apply_light_theme() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background: #f7f5ef;
            color: #1f2933;
        }
        .block-container {
            padding-top: 2rem;
            max-width: 1180px;
        }
        .hero {
            background: #ffffff;
            border: 1px solid #e6e0d6;
            border-radius: 18px;
            padding: 28px 32px;
            margin-bottom: 20px;
            box-shadow: 0 8px 24px rgba(31, 41, 51, 0.06);
        }
        .hero h1 {
            color: #17202a;
            font-size: 2.2rem;
            margin-bottom: 0.35rem;
        }
        .hero p {
            color: #5f6c7b;
            font-size: 1rem;
            margin: 0;
        }
        div[data-testid="stStatusWidget"] {
            background: #ffffff;
            border: 1px solid #e6e0d6;
            border-radius: 14px;
        }
        div[data-testid="stExpander"] {
            background: #ffffff;
            border-color: #e6e0d6;
            border-radius: 14px;
        }
        div[data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid #e6e0d6;
            border-radius: 14px;
            padding: 14px;
        }
        .stButton button {
            border-radius: 999px;
            font-weight: 600;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def safe_preview(text: str, limit: int = 220) -> str:
    clean = " ".join((text or "").split())
    return clean[:limit] + ("..." if len(clean) > limit else "")


# --- Page config ---

st.set_page_config(
    page_title="Live Web Research Agent",
    page_icon="🔎",
    layout="wide",
)

apply_light_theme()

# --- Header ---

st.markdown(
    """
    <div class="hero">
        <h1>Live Web Research Agent</h1>
        <p>Search the web, read selected pages, and write a short report with sources.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption("Olostep /searches  ·  Olostep /scrapes  ·  OpenAI report")

# --- Input ---

col_input, col_btn = st.columns([4, 1])
with col_input:
    topic = st.text_input(
        "topic",
        value="What does the Olostep API provide and how do AI agents use it?",
        label_visibility="collapsed",
        placeholder="Enter a research topic...",
    )
with col_btn:
    run = st.button("Run Research", type="primary", use_container_width=True)

with st.container(border=True):
    st.markdown("**What this demo shows**")
    st.write(
        "The app searches first, reads the top pages, then writes a report from the pages it read."
    )

# --- Workflow ---

if run:
    if not topic.strip():
        st.error("Enter a research topic first.")
        st.stop()

    if not OLOSTEP_KEY or not OPENAI_KEY:
        st.error("Add OLOSTEP_API_KEY and OPENAI_API_KEY to .env before running the demo.")
        st.stop()

    st.write("")
    st.subheader("Run Log")

    # ── Step 1: Search ──────────────────────────────────────────────────────

    links = []
    with st.status("Step 1 — Searching the web with Olostep /searches", expanded=True) as s1:
        st.write("Sending a search request to Olostep.")
        st.code(
            json.dumps({"query": topic, "limit": MAX_SEARCH_RESULTS}, indent=2),
            language="json",
        )
        try:
            links = search_web(topic)
        except Exception as e:
            st.error(f"Search failed: {e}")
            st.stop()
        st.write(f"Found {len(links)} candidate sources.")
        for i, link in enumerate(links[:3], 1):
            st.write(f"{i}. {link.get('title') or link.get('url')}")
        s1.update(
            label=f"Step 1 — Found {len(links)} sources",
            state="complete",
            expanded=False,
        )

    with st.expander(f"Search results ({len(links)} sources)", expanded=True):
        for i, link in enumerate(links, 1):
            title = link.get("title") or link["url"]
            desc = link.get("description", "")
            with st.container(border=True):
                st.markdown(f"**{i}. [{title}]({link['url']})**")
                if desc:
                    st.caption(desc)

    st.write("")

    # ── Step 2: Read pages ──────────────────────────────────────────────────

    pages = []
    with st.status(
        f"Step 2 — Reading top {PAGES_TO_READ} pages with Olostep /scrapes",
        expanded=True,
    ) as s2:
        progress = st.progress(0)
        selected_links = links[:PAGES_TO_READ]
        st.write(f"Reading {len(selected_links)} pages as Markdown.")
        for i, link in enumerate(selected_links, 1):
            url = link["url"]
            title = link.get("title") or url
            s2.update(label=f"Step 2 — Reading page {i}: {title[:65]}...")
            st.write(f"Reading page {i}: {title}")
            try:
                page = read_page(url)
                page["title"] = title
                pages.append(page)
                st.write(
                    f"HTTP {page['status']} · {len(page['content']):,} characters extracted"
                )
                if page["content"].strip():
                    st.caption(safe_preview(page["content"]))
            except Exception as e:
                st.warning(f"Skipped page {i}: {e}")
            progress.progress(i / max(len(selected_links), 1))
        s2.update(
            label=f"Step 2 — Read {len(pages)} pages",
            state="complete",
            expanded=False,
        )

    with st.expander(f"Pages read ({len(pages)})", expanded=True):
        for p in pages:
            chars = len(p["content"])
            with st.container(border=True):
                st.markdown(f"**[{p['title']}]({p['url']})**")
                st.caption(f"HTTP {p['status']}  ·  {chars:,} characters extracted")
                if p["content"].strip():
                    st.write(safe_preview(p["content"], 320))

    st.write("")

    # ── Step 3: Generate report ─────────────────────────────────────────────

    if not pages:
        st.error("No pages were successfully scraped. Try a different topic.")
        st.stop()

    report = ""
    with st.status("Step 3 — Writing research report with OpenAI", expanded=True) as s3:
        st.write("Preparing the report from scraped page content only.")
        st.write(f"Pages included: {len(pages)}")
        st.write(f"Total characters sent: {sum(len(p['content']) for p in pages):,}")
        try:
            report = generate_report(topic, pages)
        except Exception as e:
            st.error(f"Report generation failed: {e}")
            st.stop()
        st.write("Report generated.")
        s3.update(label="Step 3 — Report complete", state="complete", expanded=False)

    # ── Final report ────────────────────────────────────────────────────────

    st.write("")
    col_a, col_b, col_c = st.columns(3)
    col_a.metric("Sources found", len(links))
    col_b.metric("Pages read", len(pages))
    col_c.metric("Report length", f"{len(report):,} chars")

    st.markdown("### Research Report")
    with st.container(border=True):
        st.markdown(report)

    st.divider()
    st.caption(
        f"Completed  ·  {len(links)} sources searched  ·  "
        f"{len(pages)} pages read  ·  Olostep + OpenAI"
    )
