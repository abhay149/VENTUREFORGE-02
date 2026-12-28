
import html
import json
import re
import threading
import time
import xml.etree.ElementTree as ET
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote_plus
from urllib.request import Request, urlopen


GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
OPENALEX_URL = "https://api.openalex.org/works"
GOOGLE_NEWS_URL = "https://news.google.com/rss/search"
USER_AGENT = "VentureForge/1.4 (startup research prototype)"

_GDELT_LOCK = threading.Lock()
_LAST_GDELT_REQUEST = 0.0
_GDELT_COOLDOWN_UNTIL = 0.0

STOP_WORDS = {
    "a", "an", "the", "and", "or", "for", "to", "of", "in", "on",
    "with", "by", "from", "is", "are", "that", "this", "it", "as",
    "be", "at", "into", "their", "they", "them", "will", "can",
    "app", "application", "platform", "system", "based", "using",
    "help", "helps", "make", "making", "new", "any", "idea",
    "your", "our", "we", "you", "i", "me", "my", "us", "which",
    "who", "what", "when", "where", "how", "why", "would", "could",
    "should", "want", "needs", "need", "solution", "proposed"
}


def _normalise(text):
    """Convert text into lowercase searchable words."""
    text = (text or "").lower()
    text = text.replace("second-hand", "secondhand")
    return re.findall(r"[a-z0-9]+", text)


def _keywords(text, max_words=12):
    """Extract distinct, meaningful words while preserving their order."""
    result = []

    for word in _normalise(text):
        if word in STOP_WORDS or len(word) <= 2:
            continue

        if word not in result:
            result.append(word)

        if len(result) >= max_words:
            break

    return result


def _get_json(url, timeout=12):
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )

    with urlopen(request, timeout=timeout) as response:
        payload = response.read().decode("utf-8")

    data = json.loads(payload)

    if not isinstance(data, dict):
        raise ValueError("Unexpected response format from provider.")

    return data


def _get_text(url, timeout=12):
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/xml, text/xml",
        },
    )

    with urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


def _error_message(error):
    if isinstance(error, HTTPError):
        return f"HTTP {error.code}: {error.reason}"

    if isinstance(error, URLError):
        return f"Network error: {error.reason}"

    return str(error)


def _empty_news(status, provider, description, **extra):
    return {
        "status": status,
        "provider": provider,
        "description": description,
        "result_count": 0,
        "articles": [],
        **extra,
    }


def _parse_google_news(xml_text, max_results=8):
    """Parse RSS using XML instead of fragile regular expressions."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    articles = []

    for item in root.findall(".//item"):
        title = item.findtext("title")
        link = item.findtext("link")
        published = item.findtext("pubDate")

        if not title or not link:
            continue

        title = html.unescape(title).strip()
        link = link.strip()

        if not link.startswith(("https://", "http://")):
            continue

        source_element = item.find("source")
        source_name = (
            source_element.text.strip()
            if source_element is not None and source_element.text
            else "Google News"
        )

        articles.append({
            "title": title,
            "url": link,
            "source": source_name,
            "published_at": published.strip() if published else None,
            "source_name": source_name,
            "provider": "Google News RSS",
        })

        if len(articles) >= max_results:
            break

    return articles


def _news_search(query, max_results=8):
    """
    Search GDELT first and Google News RSS second.

    Rate limits and provider failures are reported rather than
    being interpreted as evidence that no news exists.
    """
    global _LAST_GDELT_REQUEST, _GDELT_COOLDOWN_UNTIL

    gdelt_error = None

    with _GDELT_LOCK:
        now = time.monotonic()

        if now < _GDELT_COOLDOWN_UNTIL:
            gdelt_error = (
                "GDELT is in cooldown after a previous rate limit."
            )
        else:
            wait_time = 5.2 - (now - _LAST_GDELT_REQUEST)

            if wait_time > 0:
                time.sleep(wait_time)

            _LAST_GDELT_REQUEST = time.monotonic()

            try:
                params = {
                    "query": query,
                    "mode": "ArtList",
                    "format": "json",
                    "maxrecords": min(max_results, 10),
                    "sort": "HybridRel",
                    "timespan": "3months",
                }

                data = _get_json(
                    f"{GDELT_URL}?{urlencode(params)}",
                    timeout=15,
                )

                articles = []

                for item in data.get("articles", [])[:max_results]:
                    title = item.get("title")
                    url = item.get("url")

                    if not title or not url:
                        continue

                    if not url.startswith(("https://", "http://")):
                        continue

                    articles.append({
                        "title": title,
                        "url": url,
                        "source": item.get("domain"),
                        "published_at": item.get("seendate"),
                        "source_name": item.get("sourcecountry"),
                        "provider": "GDELT",
                    })

                if articles:
                    return {
                        "status": "ok",
                        "provider": "GDELT",
                        "description": "Recent news search via GDELT.",
                        "result_count": len(articles),
                        "articles": articles,
                        "fallback_used": False,
                    }

                gdelt_error = "GDELT returned no articles for this query."

            except HTTPError as error:
                gdelt_error = _error_message(error)

                if error.code == 429:
                    _GDELT_COOLDOWN_UNTIL = time.monotonic() + 300

            except Exception as error:
                gdelt_error = _error_message(error)

    # Fallback: Google News RSS.
    try:
        params = {
            "q": f'"{query}" when:3m',
            "hl": "en-IN",
            "gl": "IN",
            "ceid": "IN:en",
        }

        rss_url = f"{GOOGLE_NEWS_URL}?{urlencode(params)}"
        xml_text = _get_text(rss_url, timeout=15)
        articles = _parse_google_news(xml_text, max_results)

        return {
            "status": "ok" if articles else "no_results",
            "provider": "Google News RSS",
            "description": "Recent news results from Google News RSS.",
            "result_count": len(articles),
            "articles": articles,
            "fallback_used": True,
            "primary_source_message": gdelt_error,
        }

    except Exception as error:
        return _empty_news(
            "unavailable",
            "Google News RSS",
            "The configured news sources could not provide results.",
            fallback_used=True,
            primary_source_message=gdelt_error,
            fallback_source_message=_error_message(error),
        )


def _abstract_from_index(index):
    """Reconstruct an OpenAlex abstract from its inverted index."""
    parts = []

    for word, positions in (index or {}).items():
        if not isinstance(positions, list):
            continue

        for position in positions:
            if isinstance(position, int):
                parts.append((position, word))

    return " ".join(word for _, word in sorted(parts))


def _paper_relevance(title, abstract, query):
    """
    Estimate whether a paper matches the supplied idea.

    This is a keyword filter, not a scientific relevance model.
    """
    title_words = set(_normalise(title))
    abstract_words = set(_normalise(abstract))
    body_words = title_words | abstract_words
    query_words = set(_keywords(query, 30))

    if not query_words:
        return 0, False

    title_matches = title_words & query_words
    abstract_matches = abstract_words & query_words

    score = (
        4 * len(title_matches)
        + len(abstract_matches - title_matches)
    )

    # Penalise generic matches that do not overlap the actual idea.
    overlap_ratio = len(query_words & body_words) / len(query_words)

    if overlap_ratio < 0.10:
        return score, False

    # A paper with no abstract needs a stronger title match.
    if not abstract_words and len(title_matches) < 2:
        return score, False

    # Require at least one meaningful matching word in the title
    # or at least two matching words in the abstract.
    relevant = (
        len(title_matches) >= 1
        or len(abstract_matches) >= 2
    )

    # Prefer papers whose title itself matches the idea.
    if len(title_matches) == 0:
        score -= 3

    return max(score, 0), relevant


def _paper_search(query, max_results=8):
    """
    Search OpenAlex with queries derived from the actual startup idea.
    """
    current_year = date.today().year
    start_year = current_year - 5
    query_keywords = _keywords(query, 12)

    if not query_keywords:
        return {
            "status": "no_results",
            "description": "No useful academic search terms were found.",
            "papers": [],
            "result_count": 0,
            "recent_publication_start_year": start_year,
            "warning": (
                "Try a more detailed idea description containing its "
                "problem, users, and proposed solution."
            ),
        }

    # Do not use a fixed textbook-specific search for every idea.
    search_queries = [
        query,
        " ".join(query_keywords[:6]),
    ]

    if len(query_keywords) >= 3:
        search_queries.append(
            " ".join(query_keywords[:5]) + " research"
        )

    collected = {}
    provider_errors = []

    for search_query in dict.fromkeys(search_queries):
        params = {
            "search": search_query,
            "filter": f"from_publication_date:{start_year}-01-01",
            "per-page": 25,
            "sort": "relevance_score:desc",
        }

        url = f"{OPENALEX_URL}?{urlencode(params)}"

        try:
            data = _get_json(url, timeout=15)

        except Exception as error:
            provider_errors.append(_error_message(error))
            continue

        for work in data.get("results", []):
            title = work.get("title") or ""

            if not title:
                continue

            abstract = _abstract_from_index(
                work.get("abstract_inverted_index")
            )

            score, relevant = _paper_relevance(
                title,
                abstract,
                query,
            )

            if not relevant or score < 3:
                continue

            work_id = work.get("id") or title
            primary_location = work.get("primary_location") or {}
            source = primary_location.get("source") or {}

            collected[work_id] = {
                "title": title,
                "publication_year": work.get("publication_year"),
                "doi": work.get("doi"),
                "url": work.get("doi") or work.get("id"),
                "cited_by_count": work.get("cited_by_count", 0),
                "publication_source": source.get("display_name"),
                "source": "OpenAlex",
                "relevance_score": score,
                "relevance_note": (
                    "Matched words from the submitted idea. "
                    "This automated filter may include irrelevant "
                    "papers; review the title, abstract, and full text."
                ),
            }

    papers = sorted(
        collected.values(),
        key=lambda paper: (
            paper["relevance_score"],
            paper["publication_year"] or 0,
            paper["cited_by_count"],
        ),
        reverse=True,
    )[:max_results]

    if papers:
        status = "ok"
    elif provider_errors and len(provider_errors) == len(
        list(dict.fromkeys(search_queries))
    ):
        status = "unavailable"
    else:
        status = "no_results"

    result = {
        "status": status,
        "description": (
            "Recent academic works matched against the submitted idea."
        ),
        "papers": papers,
        "result_count": len(papers),
        "recent_publication_start_year": start_year,
        "warning": (
            "Keyword matching is only an initial relevance filter. "
            "A returned paper is not proof of customer demand or "
            "commercial viability."
        ),
    }

    if provider_errors:
        result["provider_errors"] = provider_errors[:3]

    return result


def _competitor_searches(idea, target_market, country):
    """
    Provide discovery links only. Do not claim that competitors
    have been verified without actually checking their evidence.
    """
    query = " ".join(
        part for part in (idea, target_market, country) if part
    )

    searches = [
        {
            "label": "Find competing products",
            "url": (
                "https://www.google.com/search?q="
                + quote_plus(query + " competitors alternatives")
            ),
            "purpose": (
                "Discover products addressing similar customer needs."
            ),
        },
        {
            "label": "Find existing companies",
            "url": (
                "https://www.google.com/search?q="
                + quote_plus(query + " companies startups")
            ),
            "purpose": "Discover companies in the target market.",
        },
        {
            "label": "Find customer complaints",
            "url": (
                "https://www.google.com/search?q="
                + quote_plus(query + " reviews complaints")
            ),
            "purpose": (
                "Investigate customer frustrations and unmet needs."
            ),
        },
    ]

    return {
        "status": "search_links_provided",
        "verified_competitor_count": 0,
        "competitors": [],
        "searches": searches,
        "warning": (
            "Competitors have not been verified by this service. "
            "These search links are discovery aids only."
        ),
    }


def research_market(idea, target_market="", country=""):
    """
    Collect preliminary news and academic evidence for a startup idea.

    This function does not estimate market size, revenue, or probability
    of startup success.
    """
    idea = (idea or "").strip()
    target_market = (target_market or "").strip()
    country = (country or "").strip()

    if not idea:
        return {
            "research_status": "unavailable",
            "error": "A startup idea is required.",
        }

    # Include market and country context in the news query.
    search_context = " ".join(
        part for part in (idea, target_market, country) if part
    )

    search_terms = _keywords(search_context, 12)
    news_query = " ".join(search_terms[:8]) or idea[:120]
    academic_query = idea[:500]

    news = _news_search(news_query)
    academic = _paper_search(academic_query)

    source_statuses = [
        news.get("status"),
        academic.get("status"),
    ]

    if all(status == "ok" for status in source_statuses):
        research_status = "completed"
    elif any(status == "ok" for status in source_statuses):
        research_status = "partial"
    else:
        research_status = "unavailable"

    return {
        "research_query": {
            "idea": idea,
            "search_terms": search_terms,
            "news_query": news_query,
            "academic_query": academic_query,
            "target_market": target_market,
            "country": country,
        },
        "news_evidence": news,
        "academic_evidence": academic,
        "competitor_discovery": _competitor_searches(
            idea,
            target_market,
            country,
        ),
        "research_status": research_status,
        "evidence_summary": {
            "news_articles_found": news.get("result_count", 0),
            "academic_papers_found": academic.get("result_count", 0),
            "competitors_verified": 0,
            "note": (
                "Zero verified competitors means none have been verified "
                "by this service; it does not mean no competitors exist."
            ),
        },
        "interpretation_limits": [
            "News coverage does not prove demand, revenue, or market size.",
            "Academic publications do not establish commercial viability.",
            "A successful API request can return no relevant results.",
            "Academic relevance is estimated from title and abstract keywords.",
            "Some papers may be missed when abstracts are unavailable.",
            "Citation counts do not prove that a paper is correct or current.",
            "Competitor links are discovery links, not verified competitor analysis.",
            "No live market-size estimate or startup success probability is calculated.",
        ],
    }
