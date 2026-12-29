"""Optional reading material for one return. Only wikipedia() uses the network."""
import json
from http.client import HTTPSConnection, HTTPException
from urllib.parse import urlencode


# Original prompts dedicated to the public domain under CC0 1.0.
CARDS = {
    "ocean": "Imagine drawing a map of the ocean using travel time between waves instead of distance.",
    "sound": "Listen for the quietest sound in an imagined city. What did you have to subtract to hear it?",
    "light": "A shadow crosses the same garden in winter and summer. How could the paths become a calendar?",
    "sky": "Sketch an imaginary constellation from the gaps between stars.",
    "ocean-night": "What would a nocturnal map of the ocean look like if its only landmarks emitted light?",
    "math": "Take a walk where every left turn doubles the length of your next step. Which paths close?",
}


def wikipedia(query):
    """Retrieve a bounded list of page titles and links. Never follow redirects."""
    params = urlencode(dict(action="query", list="search", srsearch=query,
                            srlimit=5, srprop="", format="json"))
    conn = HTTPSConnection("en.wikipedia.org", timeout=5)
    try:
        conn.request("GET", "/w/api.php?" + params, headers={
            "User-Agent": "ConsentProtocolDraft/0.1 (https://github.com/towkneed/consent-protocol)"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("search unavailable")
        raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError("response too large")
        data = json.loads(raw.decode("utf-8"))
        hits = data["query"]["search"]
        if not isinstance(hits, list) or len(hits) > 5:
            raise ValueError("invalid response")
        cards = {}
        for hit in hits:
            title, page = hit["title"], hit["pageid"]
            if (type(page) is not int or page <= 0 or not isinstance(title, str)
                    or not 1 <= len(title) <= 256 or not title.isprintable()):
                raise ValueError("invalid result")
            cards[f"https://en.wikipedia.org/?curid={page}"] = title
        return cards
    finally:
        conn.close()


def discover(source, query, allow_web, search=wikipedia):
    """Return a status and candidates. No automatic substitution or retry."""
    if source == "quiet":
        return "quiet", {}
    if source == "local":
        cards = {key: text for key, text in CARDS.items()
                 if query.casefold() in (key + " " + text).casefold()}
    elif source == "wikipedia" and allow_web:
        try:
            cards = search(query)
        except (OSError, HTTPException, ValueError, KeyError, TypeError, RecursionError):
            return "unavailable", {}
    else:
        return "disabled", {}
    return ("available" if cards else "no-match"), cards
