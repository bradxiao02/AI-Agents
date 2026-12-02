import ipaddress
import re
from urllib.parse import urlparse


SUSPICIOUS_KEYWORDS = {
    "login",
    "verify",
    "verification",
    "account",
    "update",
    "secure",
    "password",
    "banking",
    "signin",
    "confirm",
    "authentication",
    "wallet",
    "suspended",
    "recovery",
}

SHORTENING_SERVICES = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "is.gd",
    "ow.ly",
    "buff.ly",
    "rebrand.ly",
    "shorturl.at",
}


def _normalise_url(url: str) -> str:
    url = url.strip()

    if not url:
        raise ValueError("URL cannot be empty.")

    if "://" not in url:
        url = f"http://{url}"

    return url


def _is_ip_address(hostname: str) -> int:
    try:
        ipaddress.ip_address(hostname)
        return 1
    except ValueError:
        return 0


def extract_url_features(url: str) -> dict:
    url = _normalise_url(url)
    parsed = urlparse(url)

    hostname = (parsed.hostname or "").lower()
    path = parsed.path or ""
    query = parsed.query or ""

    if not hostname:
        raise ValueError("URL must contain a valid hostname.")

    url_lower = url.lower()

    try:
        port = parsed.port
        has_nonstandard_port = int(
            port is not None and port not in {80, 443}
        )
    except ValueError:
        has_nonstandard_port = 1

    labels = hostname.split(".")

    features = {
        "url_length": len(url),
        "hostname_length": len(hostname),
        "path_length": len(path),
        "query_length": len(query),
        "dot_count": url.count("."),
        "hyphen_count": url.count("-"),
        "underscore_count": url.count("_"),
        "slash_count": url.count("/"),
        "question_mark_count": url.count("?"),
        "equals_count": url.count("="),
        "at_symbol_count": url.count("@"),
        "ampersand_count": url.count("&"),
        "digit_count": sum(char.isdigit() for char in url),
        "subdomain_count": max(len(labels) - 2, 0),
        "has_https": int(parsed.scheme.lower() == "https"),
        "has_ip_address": _is_ip_address(hostname),
        "has_nonstandard_port": has_nonstandard_port,
        "has_punycode": int("xn--" in hostname),
        "has_encoded_characters": int("%" in url),
        "has_fragment": int(bool(parsed.fragment)),
        "has_double_slash_in_path": int("//" in path),
        "is_shortened_url": int(hostname in SHORTENING_SERVICES),
        "suspicious_keyword_count": sum(
            keyword in url_lower
            for keyword in SUSPICIOUS_KEYWORDS
        ),
        "digit_ratio": (
            sum(char.isdigit() for char in url) / len(url)
        ),
        "hostname_has_hyphen": int("-" in hostname),
        "hostname_has_digits": int(
            any(char.isdigit() for char in hostname)
        ),
        "path_has_executable_extension": int(
            bool(re.search(r"\.(exe|scr|bat|cmd|msi|js)(?:$|\?)", url_lower))
        ),
    }

    return features