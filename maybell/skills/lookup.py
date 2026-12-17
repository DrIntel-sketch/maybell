"""
lookup.py - FEATURE 3: "what is gravity?" answered from Wikipedia.

STRATEGY (cheapest first)
    1. knowledge.json  - your own curated answers: instant and offline.
    2. Wikipedia       - needs internet; results are cached in memory.
    3. Friendly failure - no internet / nothing found.

This skill is Priority.FALLBACK: it only gets a say if no other skill wanted
the sentence. Otherwise "what is the time" would be sent to Wikipedia!

Uses only Python's standard library (urllib), so there is nothing to install.
PRIVACY NOTE: the topic you ask about is sent to Wikipedia.
"""
from __future__ import annotations

import json
import logging
import re
import urllib.parse
import urllib.request
from difflib import get_close_matches
from functools import lru_cache

from maybell import config
from maybell.registry import Priority, skill

log = logging.getLogger(__name__)


def load_knowledge(path=config.KNOWLEDGE_FILE) -> dict[str, str]:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return {str(k).lower(): str(v) for k, v in data.items()}
    except (OSError, ValueError) as exc:
        log.warning("Could not load knowledge file: %s", exc)
        return {}


KNOWLEDGE = load_knowledge()   # loaded once, when the module is first imported


def find_local(topic: str) -> str | None:
    """Exact match, else a close fuzzy match on the TOPIC only.
    (The old code fuzzy-matched the whole sentence, which was sloppy.)"""
    if topic in KNOWLEDGE:
        return KNOWLEDGE[topic]
    close = get_close_matches(topic, KNOWLEDGE.keys(), n=1, cutoff=0.8)
    return KNOWLEDGE[close[0]] if close else None


def clean_extract(text: str) -> str | None:
    """Make Wikipedia text pleasant to HEAR."""
    text = re.sub(r"\s*\([^)]*\)", "", text)     # drop (pronunciations, dates...)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return None
    limit = config.MAX_ANSWER_CHARS
    if len(text) > limit:
        cut = text[:limit]
        end = cut.rfind(". ")                    # cut at a sentence end if possible
        text = cut[: end + 1] if end > 0 else cut.rstrip() + "..."
    return text


@lru_cache(maxsize=64)   # remember the last 64 answers: asking twice is instant
def fetch_summary(topic: str) -> str | None:
    """Ask Wikipedia for the intro of the best-matching article.

    ONE request: `generator=search` finds the best page and `prop=extracts`
    returns its intro text. Raises OSError on network trouble (the skill
    catches it); returns None if nothing was found.
    """
    params = urllib.parse.urlencode({   # urlencode escapes spaces etc. safely
        "action": "query", "format": "json", "redirects": 1,
        "generator": "search", "gsrsearch": topic, "gsrlimit": 1,
        "prop": "extracts", "exintro": 1, "explaintext": 1, "exsentences": 2,
    })
    request = urllib.request.Request(
        f"{config.WIKI_API_URL}?{params}", headers={"User-Agent": config.USER_AGENT}
    )
    with urllib.request.urlopen(request, timeout=config.NETWORK_TIMEOUT) as response:
        payload = json.load(response)
    pages = payload.get("query", {}).get("pages", {})
    if not pages:
        return None
    best = min(pages.values(), key=lambda page: page.get("index", 0))  # rank 1
    return clean_extract(best.get("extract", ""))


QUESTION = (
    r"^(?:what is|what's|what are|who is|who's|who was|tell me about|explain|"
    r"define|look up|search for)\s+(?:an? |the )?(?P<topic>.+)$"
)


@skill(QUESTION, priority=Priority.FALLBACK)
def answer_question(match, ctx):
    topic = match.group("topic").strip()

    local = find_local(topic)
    if local:
        return local

    try:
        summary = fetch_summary(topic)
    except (OSError, ValueError) as exc:
        # URLError and timeouts are OSErrors; bad JSON is a ValueError.
        log.info("Lookup failed for %r: %s", topic, exc)
        return "I can't reach the internet right now, and I don't have that one saved."
    if summary is None:
        return f"I couldn't find anything about {topic}."
    return summary
