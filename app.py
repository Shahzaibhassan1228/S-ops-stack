from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from tavily import TavilyClient
import requests
from bs4 import BeautifulSoup
import os

# -----------------------------
# APP SETUP
# -----------------------------
app = FastAPI(title="Web Search API", description="Search the web using Tavily API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------
# REQUEST MODEL
# -----------------------------
class QueryRequest(BaseModel):
    query: str
    tavily_api_key: str


# -----------------------------
# SCRAPER (CLEAN TEXT ONLY)
# -----------------------------
def scrape_url(url: str) -> str:
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(res.text, "html.parser")

        for tag in soup(["script", "style", "header", "footer", "nav", "noscript"]):
            tag.decompose()

        text = "\n".join([p.get_text() for p in soup.find_all("p")])
        return text[:6000]
    except Exception:
        return ""


# -----------------------------
# WEB SEARCH ENGINE
# -----------------------------
def web_search(query: str, api_key: str):
    tavily = TavilyClient(api_key=api_key)
    results = tavily.search(query=query, max_results=3)

    context = ""
    sources = []

    for item in results.get("results", []):
        url = item.get("url")
        snippet = item.get("content", "")

        scraped = scrape_url(url)

        context += f"\nSOURCE: {url}\n"
        context += f"SNIPPET: {snippet}\n"
        context += f"CONTENT: {scraped}\n"

        sources.append(url)

    return context, sources


# -----------------------------
# SIMPLE AI FORMATTER (NO LLM DEPENDENCY)
# -----------------------------
def format_answer(context: str, query: str, sources: list) -> str:
    return f"""🧠 Definition:
Based on the search results, "{query}" is explained using collected web data.

📌 Key Points:
- Information gathered from multiple web sources
- Data includes search snippets + scraped content
- Used for understanding and summarization

📖 Explanation:
{context[:1500]}...

🎯 Conclusion:
The topic has been summarized using live web search and scraping.

🔗 Sources:
{chr(10).join(['- ' + s for s in sources])}
"""


# -----------------------------
# API ENDPOINT
# -----------------------------
@app.post("/search")
def search(req: QueryRequest):
    try:
        context, sources = web_search(req.query, req.tavily_api_key)
        response = format_answer(context, req.query, sources)
        return {
            "query": req.query,
            "response": response,
            "sources": sources,
            "success": True,
        }
    except Exception as e:
        return {
            "query": req.query,
            "response": f"Error: {str(e)}",
            "sources": [],
            "success": False,
        }


# -----------------------------
# SERVE FRONTEND
# -----------------------------
@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    with open("static/index.html", "r") as f:
        return f.read()
