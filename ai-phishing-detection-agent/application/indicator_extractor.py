
"""Extract and normalize security indicators from submitted content."""

import ipaddress
import re

from urllib.parse import urlsplit, urlunsplit


MAX_CONTENT_LENGTH = 2_000_000
MAX_INDICATORS = 100
MAX_URLS = 20

URL_PATTERN = re.compile(
    r"https?://[^\s<>\"']+",
    flags=re.IGNORECASE,
)

EMAIL_PATTERN = re.compile(
    r"(?<![\w.+-])[\w.+-]{1,64}@"
    r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+"
    r"[a-zA-Z]{2,63}"
    r"(?![\w-]|\.[a-zA-Z0-9])"
)

DOMAIN_PATTERN = re.compile(
    r"(?<![@\w.-])"
    r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+"
    r"[a-zA-Z]{2,63}"
    r"(?![\w.-])"
)

IPV4_PATTERN = re.compile(
    r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w])"
)

IPV6_PATTERN = re.compile(
    r"(?<![\w:])"
    r"(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{0,4}"
    r"(?![\w:])"
)

LOCAL_SUFFIXES = (
    ".local",
    ".internal",
    ".localhost",
    ".test",
    ".example",
)

SHORT_URL_SUFFIXES = (
    ".invalid",
)


def _clean_candidate(value: str) -> str:
    """Remove common punctuation surrounding extracted indicators."""

    return value.strip().rstrip(".,;:!?)\"]}'")


def _normalise_url(value: str) -> str | None:
    """Validate and normalize an HTTP or HTTPS URL."""

    if not isinstance(value, str):
        return None

    value = _clean_candidate(value)

    if not value or len(value) > 4096:
        return None

    candidate = value

    if "://" not in candidate:
        candidate = "https://" + candidate

    try:
        parsed = urlsplit(candidate)

        if parsed.scheme.lower() not in {"http", "https"}:
            return None

        if not parsed.hostname:
            return None

        # Credentials in URLs are not accepted.
        if parsed.username is not None or parsed.password is not None:
            return None

        hostname = parsed.hostname.rstrip(".").lower()

        if not hostname:
            return None

        # Validate port syntax and range.
        port = parsed.port

        if port is not None and not 1 <= port <= 65535:
            return None

        # Normalize internationalized domain names.
        try:
            address = ipaddress.ip_address(hostname)
            normalized_host = address.compressed
            if address.version == 6:
                normalized_host = f"[{normalized_host}]"
        except ValueError:
            try:
                normalized_host = hostname.encode("idna").decode("ascii")
            except UnicodeError:
                return None

            if len(normalized_host) > 253:
                return None

            labels = normalized_host.split(".")

            if len(labels) < 2:
                return None

            if any(
                not label
                or len(label) > 63
                or label.startswith("-")
                or label.endswith("-")
                for label in labels
            ):
                return None

        netloc = normalized_host

        if port is not None:
            default_port = (
                parsed.scheme.lower() == "http" and port == 80
            ) or (
                parsed.scheme.lower() == "https" and port == 443
            )

            if not default_port:
                netloc = f"{netloc}:{port}"

        return urlunsplit((
            parsed.scheme.lower(),
            netloc,
            parsed.path or "",
            parsed.query,
            "",  # Fragments are not sent to web servers.
        ))

    except (ValueError, UnicodeError):
        return None


def _normalise_domain(value: str) -> str | None:
    """Validate and normalize a domain name."""

    if not isinstance(value, str):
        return None

    candidate = value.strip().rstrip(".").lower()

    if not candidate or len(candidate) > 253:
        return None

    try:
        # IP addresses are handled separately.
        ipaddress.ip_address(candidate)
        return None
    except ValueError:
        pass

    try:
        candidate = candidate.encode("idna").decode("ascii")
    except UnicodeError:
        return None

    labels = candidate.split(".")

    if len(labels) < 2:
        return None

    for label in labels:
        if (
            not label
            or len(label) > 63
            or label.startswith("-")
            or label.endswith("-")
            or not re.fullmatch(r"[a-z0-9-]+", label)
        ):
            return None

    if not re.fullmatch(r"[a-z]{2,63}", labels[-1]):
        return None

    return candidate


def _normalise_ip(value: str) -> str | None:
    """Validate and normalize IPv4 or IPv6 addresses."""

    if not isinstance(value, str):
        return None

    try:
        return ipaddress.ip_address(value.strip()).compressed
    except ValueError:
        return None


def _is_local_hostname(hostname: str) -> bool:
    """Identify localhost and common local-use domain suffixes."""

    hostname = hostname.lower().rstrip(".")

    return (
        hostname == "localhost"
        or "." not in hostname
        or hostname.endswith(LOCAL_SUFFIXES)
        or hostname.endswith(SHORT_URL_SUFFIXES)
    )


def extract_urls(content: str, analysis_type: str) -> list[str]:
    """Extract unique HTTP/HTTPS URLs from submitted content."""

    if not isinstance(content, str):
        return []

    if len(content) > MAX_CONTENT_LENGTH:
        return []

    if analysis_type == "url":
        candidates = [content.strip()]
    elif analysis_type in {"email", "message"}:
        candidates = URL_PATTERN.findall(content)
    else:
        return []

    cleaned = []
    seen = set()

    for candidate in candidates:
        candidate = _clean_candidate(candidate)

        if not candidate:
            continue

        normalized = _normalise_url(candidate)

        if normalized and normalized not in seen:
            seen.add(normalized)
            cleaned.append(candidate)

        if len(cleaned) >= MAX_URLS:
            break

    return cleaned


def is_public_lookup_candidate(url: str) -> bool:
    """Check whether a URL is suitable for external reputation lookup."""

    normalized = _normalise_url(url)

    if not normalized:
        return False

    try:
        parsed = urlsplit(normalized)
        hostname = parsed.hostname

        if not hostname or _is_local_hostname(hostname):
            return False

        try:
            address = ipaddress.ip_address(hostname)

            if not address.is_global:
                return False

        except ValueError:
            # A valid public-looking domain can be queried.
            if _normalise_domain(hostname) is None:
                return False

        return True

    except (ValueError, UnicodeError):
        return False


def extract_external_urls(content: str, analysis_type: str) -> list[str]:
    """Return public-looking URLs suitable for reputation lookups."""

    return [
        url
        for url in extract_urls(content, analysis_type)
        if is_public_lookup_candidate(url)
    ]


def extract_indicators(
    content: str,
    analysis_type: str,
) -> list[dict]:
    """
    Extract structured URL, domain, IP and email indicators.

    This function does not perform network requests. It returns indicators
    for local storage and later analysis.
    """

    if not isinstance(content, str):
        return []

    if not content.strip() or len(content) > MAX_CONTENT_LENGTH:
        return []

    if analysis_type not in {"email", "url", "message"}:
        return []

    indicators = []
    seen = set()

    def add_indicator(
        indicator_type: str,
        original: str,
        normalized: str,
        source: str,
    ) -> None:
        key = (indicator_type, normalized.lower())

        if key in seen or len(indicators) >= MAX_INDICATORS:
            return

        seen.add(key)

        indicators.append({
            "indicator_type": indicator_type,
            "indicator_value": original,
            "normalized_value": normalized,
            "source": source,
            "is_suspicious": False,
        })

    # URLs and domains embedded in URLs.
    for url in extract_urls(content, analysis_type):
        normalized_url = _normalise_url(url)

        if not normalized_url:
            continue

        add_indicator("url", url, normalized_url, "content_extraction")

        hostname = urlsplit(normalized_url).hostname

        if not hostname:
            continue

        normalized_ip = _normalise_ip(hostname)

        if normalized_ip:
            add_indicator(
                "ip",
                hostname,
                normalized_ip,
                "url_host_extraction",
            )
        else:
            normalized_domain = _normalise_domain(hostname)

            if normalized_domain:
                add_indicator(
                    "domain",
                    hostname,
                    normalized_domain,
                    "url_host_extraction",
                )

    # Email addresses.
    for match in EMAIL_PATTERN.finditer(content):
        email = match.group(0)
        normalized_email = email.lower()

        add_indicator(
            "email",
            email,
            normalized_email,
            "content_extraction",
        )

    # IPv4 addresses.
    for match in IPV4_PATTERN.finditer(content):
        candidate = match.group(0)
        normalized_ip = _normalise_ip(candidate)

        if normalized_ip:
            add_indicator(
                "ip",
                candidate,
                normalized_ip,
                "content_extraction",
            )

    # IPv6 addresses.
    for match in IPV6_PATTERN.finditer(content):
        candidate = match.group(0)
        normalized_ip = _normalise_ip(candidate)

        if normalized_ip:
            add_indicator(
                "ip",
                candidate,
                normalized_ip,
                "content_extraction",
            )

    # Standalone domain names.
    for match in DOMAIN_PATTERN.finditer(content):
        candidate = match.group(0)
        normalized_domain = _normalise_domain(candidate)

        if normalized_domain:
            add_indicator(
                "domain",
                candidate,
                normalized_domain,
                "content_extraction",
            )

    return indicators
