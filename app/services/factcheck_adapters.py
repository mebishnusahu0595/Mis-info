import requests
import logging
from app.core.config import settings
from typing import List, Dict

logger = logging.getLogger(__name__)

def query_google_fact_check(text: str) -> List[Dict]:
    if not settings.GOOGLE_FACT_CHECK_API_KEY:
        logger.debug("Google Fact Check API key not configured.")
        return []
    try:
        params = {"query": text, "key": settings.GOOGLE_FACT_CHECK_API_KEY}
        resp = requests.get("https://factchecktools.googleapis.com/v1alpha1/claims:search", params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        results = []
        for item in hits[:5]:  # Limit to top 5
            verdict = item.get('verdict', '').lower()
            if verdict in ['true', 'false']:
                results.append({
                    'title': item.get('title') or item.get('slug') or None,
                    'url': item.get('url') or None,
                    'snippet': (item.get('body') and (item.get('body')[:200])) or None,
                    'source': 'Internet',
                    'verdict': verdict,
                    'reasons_pro': item.get('reasons_pro', []),
                    'reasons_con': item.get('reasons_con', []),
                })
        return results
    except Exception as exc:
        logger.exception("Google Fact Check query failed: %s", exc)
        return []

def query_politifact(text: str) -> List[Dict]:
    if not settings.POLITIFACT_API_KEY:
        logger.debug("PolitiFact API key not configured.")
        return []
    logger.info("PolitiFact adapter is a placeholder; no public API in this implementation.")
    return []

def query_snopes(text: str) -> List[Dict]:
    if not settings.SNOPES_API_KEY:
        logger.debug("Snopes API key not configured.")
        return []
    logger.info("Snopes adapter is a placeholder; no public API in this implementation.")
    return []


def query_web_fact_check(text: str) -> List[Dict]:
    """Fallback: Search fact-check sites on the web for the claim."""
    try:
        import requests
        from bs4 import BeautifulSoup
        # Query factcheck.org
        search_url = "https://www.factcheck.org/search/"
        params = {"q": text[:100]}  # Limit query length
        resp = requests.get(search_url, params=params, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')
        results = []
        # Parse search results (this is a simple scrape; may need adjustment)
        for item in soup.find_all('article', limit=3):
            title = item.find('h3')
            link = item.find('a')
            if title and link:
                results.append({
                    'title': title.get_text(strip=True),
                    'url': link.get('href'),
                    'snippet': item.get_text(strip=True)[:200],
                    'source': 'internet',
                })
        return results
    except Exception as exc:
        logger.exception("Web fact-check query failed: %s", exc)
        return []


def query_groq(text: str) -> List[Dict]:
    """Use Groq AI API to fact-check the text and provide verdict with reasons."""
    if not settings.GROQ_API_KEY:
        logger.debug("GROQ API key not configured.")
        return []
    try:
        from groq import Groq
        client = Groq(api_key=settings.GROQ_API_KEY)
        prompt = f"""Fact-check the following claim: "{text}"

Provide a JSON response with:
- verdict: "true" or "false"
- reasons_pro: array of strings supporting true
- reasons_con: array of strings supporting false
- explanation: short summary

Respond only with valid JSON."""
        completion = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=512,
        )
        response_text = completion.choices[0].message.content.strip()
        import json
        data = json.loads(response_text)
        verdict = data.get('verdict', '').lower()
        if verdict in ['true', 'false']:
            return [{
                'title': text[:50],
                'source': 'groq',
                'verdict': verdict,
                'reasons_pro': data.get('reasons_pro', []),
                'reasons_con': data.get('reasons_con', []),
                'snippet': data.get('explanation', ''),
            }]
        return []
    except Exception as exc:
        logger.exception("GROQ AI query failed: %s", exc)
        return []
