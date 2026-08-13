import hashlib
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# parameters that identify the campaign that sent you, never the document
_TRACKING_PARAMS = (
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "utm_id",
    "gclid",
    "fbclid",
    "msclkid",
    "mc_cid",
    "mc_eid",
    "ref",
    "ref_src",
    "igshid",
    "spm",
)


def normalize_url(url: str) -> str:
    """Collapse the cosmetic differences between two URLs for the same page.

    Providers hand back the same document with different casing, a trailing
    slash, or a tracking query attached, and each variation would otherwise
    count as a separate result.
    """

    text = str(url or "").strip()
    if not text:
        return ""

    if "//" not in text.split("?", 1)[0]:
        text = f"https://{text}"

    parts = urlsplit(text)

    # http and https address the same document in practice — one provider
    # returning the http form must not create a second copy of the page
    scheme = "https"

    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    # default ports say nothing about identity
    if host.endswith(":443") or host.endswith(":80"):
        host = host.rsplit(":", 1)[0]

    path = parts.path.rstrip("/") or "/"

    query = urlencode(
        [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
         if k.lower() not in _TRACKING_PARAMS]
    )

    # fragments address a position inside the document, not a different one
    return urlunsplit((scheme, host, path, query, ""))


def result_id(url: str) -> str:
    """Stable dedup key for a URL. Same page from two providers, one id."""
    return hashlib.sha1(normalize_url(url).encode("utf-8")).hexdigest()[:16]
