
"""Safe validation and normalisation of threat indicators."""

import ipaddress
import re

from urllib.parse import urlsplit, urlunsplit


MAX_INDICATOR_LENGTH = 4096

LOCAL_DOMAIN_SUFFIXES = {
    "localhost",
    "local",
    "internal",
    "test",
    "invalid",
    "example",
}


def _normalize_domain(value: str) -> str:
    """Validate and normalize a fully qualified domain name."""

    domain = value.strip().lower().rstrip(".")

    if not domain or len(domain) > 253:
        raise ValueError("Invalid domain length.")

    if "://" in domain or "/" in domain or "@" in domain:
        raise ValueError("Expected a domain, not a URL.")

    try:
        domain = domain.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ValueError("Invalid internationalised domain.") from exc

    labels = domain.split(".")

    if len(labels) < 2:
        raise ValueError("A fully qualified domain is required.")

    if labels[-1] in LOCAL_DOMAIN_SUFFIXES:
        raise ValueError("Local or reserved domains are not accepted.")

    for label in labels:
        if (
            not label
            or len(label) > 63
            or not re.fullmatch(
                r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?",
                label,
            )
        ):
            raise ValueError("Invalid domain format.")

    return domain


def _normalize_ip(value: str) -> str:
    """Validate and normalize a publicly routable IP address."""

    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ValueError("Invalid IP address.") from exc

    if not address.is_global:
        raise ValueError(
            "Private, reserved or non-public IP addresses are not accepted."
        )

    return address.compressed


def normalize_indicator(value: str, indicator_type: str) -> str:
    """Validate and normalize URL, domain or public IP indicators."""

    if not isinstance(value, str):
        raise ValueError("Indicator must be a string.")

    value = value.strip()

    if (
        not value
        or len(value) > MAX_INDICATOR_LENGTH
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
    ):
        raise ValueError(
            "Indicator is empty, invalid or exceeds the size limit."
        )

    if not isinstance(indicator_type, str):
        raise ValueError("Indicator type must be a string.")

    indicator_type = indicator_type.strip().lower()

    if indicator_type == "ip":
        return _normalize_ip(value)

    if indicator_type == "domain":
        return _normalize_domain(value)

    if indicator_type == "url":
        candidate = value

        if not re.match(
            r"^[a-zA-Z][a-zA-Z0-9+.-]*://",
            candidate,
        ):
            candidate = "https://" + candidate

        try:
            parsed = urlsplit(candidate)

            if parsed.scheme.lower() not in {"http", "https"}:
                raise ValueError("Unsupported URL scheme.")

            if not parsed.hostname:
                raise ValueError("URL has no hostname.")

            if "@" in parsed.netloc:
                raise ValueError(
                    "URLs containing credentials are not accepted."
                )

            hostname = parsed.hostname.lower().rstrip(".")

            try:
                address = ipaddress.ip_address(hostname)
                host = _normalize_ip(str(address))
                is_ipv6 = address.version == 6

            except ValueError as ip_error:
                if re.fullmatch(r"[0-9.]+", hostname):
                    raise ValueError("Invalid IP address.") from ip_error

                host = _normalize_domain(hostname)
                is_ipv6 = False

            port = parsed.port

            if port is not None and not 1 <= port <= 65535:
                raise ValueError("Invalid URL port.")

            netloc = f"[{host}]" if is_ipv6 else host

            if port is not None:
                netloc = f"{netloc}:{port}"

            return urlunsplit((
                parsed.scheme.lower(),
                netloc,
                parsed.path or "/",
                parsed.query,
                parsed.fragment,
            ))

        except (ValueError, UnicodeError) as exc:
            raise ValueError(f"Invalid URL: {exc}") from exc

    raise ValueError("Unsupported indicator type.")
