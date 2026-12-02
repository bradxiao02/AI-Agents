
"""Local structural URL analysis rules."""

import ipaddress
import re

from urllib.parse import urlsplit, unquote

from detection.findings import create_finding


SHORTENERS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "is.gd",
    "cutt.ly",
    "ow.ly",
    "buff.ly",
    "rebrand.ly",
}

SUSPICIOUS_KEYWORDS = {
    "login",
    "verify",
    "verification",
    "secure",
    "account",
    "password",
    "signin",
    "update",
    "wallet",
    "payment",
    "banking",
    "confirm",
}

DANGEROUS_EXTENSIONS = {
    ".exe",
    ".scr",
    ".bat",
    ".cmd",
    ".ps1",
    ".vbs",
    ".js",
    ".msi",
    ".hta",
}


def analyze_url(url: str) -> list[dict]:
    """Inspect URL structure and return security findings."""

    findings = []

    if not isinstance(url, str) or not url.strip():
        return findings

    original_url = url.strip()

    if len(original_url) > 4096:
        findings.append(
            create_finding(
                indicator="excessive_url_length",
                severity="medium",
                confidence=0.85,
                description="URL exceeds the supported analysis length.",
                evidence=f"URL length: {len(original_url)} characters.",
            )
        )
        return findings

    candidate = original_url

    # Allow users to submit a URL without its scheme.
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", candidate):
        candidate = "https://" + candidate

    try:
        parsed = urlsplit(candidate)

        hostname = parsed.hostname

        if not hostname:
            return findings

        hostname = hostname.lower().rstrip(".")

    except ValueError:
        return findings

    
    def add(indicator, severity, confidence, description, evidence):
        findings.append(
            create_finding(
                indicator=indicator,
                severity=severity,
                confidence=confidence,
                description=description,
                evidence=evidence,
                normalized_value=f"{indicator}:{hostname}",
            )
        )


    # 1. Non-HTTPS scheme
    if parsed.scheme.lower() not in {"https"}:
        add(
            "url_not_using_https",
            "low",
            0.80,
            "URL does not use HTTPS.",
            f"Scheme detected: {parsed.scheme}",
        )

    # 2. IP address used instead of a hostname
    try:
        ipaddress.ip_address(hostname)

        add(
            "ip_address_host",
            "high",
            0.95,
            "URL uses a direct IP address as its host.",
            f"Host: {hostname}",
        )
    except ValueError:
        pass

    # 3. Punycode domain
    if "xn--" in hostname:
        add(
            "punycode_domain",
            "medium",
            0.90,
            "URL contains a punycode hostname.",
            f"Host: {hostname}",
        )

    # 4. Excessive subdomains
    labels = hostname.split(".")

    if len(labels) >= 5:
        add(
            "excessive_subdomains",
            "medium",
            0.80,
            "Hostname contains an unusually large number of labels.",
            f"Host: {hostname}",
        )

    # 5. URL shortening service
    if hostname in SHORTENERS:
        add(
            "url_shortener",
            "medium",
            0.90,
            "URL uses a recognised URL shortening service.",
            f"Host: {hostname}",
        )

    # 6. Username/password embedded in URL
    if parsed.username or parsed.password:
        add(
            "embedded_url_credentials",
            "high",
            0.95,
            "URL contains embedded user information.",
            f"Host: {hostname}",
        )

    # 7. Unusually long URL
    if len(original_url) > 150:
        add(
            "long_url",
            "low",
            0.75,
            "URL is unusually long.",
            f"Length: {len(original_url)} characters.",
        )

    # 8. Excessive special characters
    special_count = sum(
        original_url.count(char)
        for char in ("@", "%", "=", "&")
    )

    if special_count >= 8:
        add(
            "excessive_url_special_characters",
            "medium",
            0.80,
            "URL contains an unusually high number of special characters.",
            f"Special character count: {special_count}",
        )

    # 9. Suspicious keywords
    decoded_url = unquote(original_url).lower()

    matched_keywords = sorted(
        keyword
        for keyword in SUSPICIOUS_KEYWORDS
        if keyword in decoded_url
    )

    if matched_keywords:
        add(
            "suspicious_url_keywords",
            "medium",
            0.75,
            "URL contains words commonly associated with account or payment actions.",
            f"Matched terms: {', '.join(matched_keywords)}",
        )

    # 10. Encoded characters
    if re.search(r"%[0-9a-fA-F]{2}", original_url):
        add(
            "percent_encoded_url",
            "low",
            0.75,
            "URL contains percent-encoded characters.",
            "Percent encoding was detected.",
        )

    # 11. Suspicious executable file extension
    path = parsed.path.lower()

    if any(path.endswith(ext) for ext in DANGEROUS_EXTENSIONS):
        add(
            "executable_file_url",
            "high",
            0.95,
            "URL points to a potentially executable file.",
            f"Path: {parsed.path}",
        )

    # 12. Fragment-based obfuscation
    if parsed.fragment and "@" in parsed.fragment:
        add(
            "suspicious_url_fragment",
            "medium",
            0.85,
            "URL fragment contains an unusual at-sign character.",
            f"Fragment: {parsed.fragment[:150]}",
        )

    return findings
