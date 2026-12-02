
"""Email header and content analysis."""

import re

from email import policy
from email.parser import Parser
from email.utils import parseaddr

from detection.findings import create_finding
from detection.rules.url_rules import analyze_url
from detection.rules.message_rules import analyze_message


DANGEROUS_ATTACHMENTS = {
    ".exe", ".scr", ".bat", ".cmd", ".com",
    ".ps1", ".vbs", ".js", ".msi", ".hta",
    ".jar", ".iso", ".lnk",
}


def _extract_urls(text):
    """Extract URLs from email content without visiting them."""

    if not text:
        return []

    matches = re.findall(
        r"https?://[^\s<>\"']+",
        text,
        flags=re.IGNORECASE,
    )

    cleaned = []

    for url in matches:
        cleaned.append(url.rstrip(".,;:!?)\"]}'"))

    return list(dict.fromkeys(cleaned))


def analyze_email(raw_email: str) -> list[dict]:
    """Inspect a raw email message and return security findings."""

    findings = []

    if not isinstance(raw_email, str) or not raw_email.strip():
        return findings

    if len(raw_email) > 2_000_000:
        findings.append(
            create_finding(
                indicator="email_exceeds_size_limit",
                severity="medium",
                confidence=1.0,
                description="Email exceeds the supported analysis size.",
                evidence=f"Input size: {len(raw_email)} characters.",
            )
        )
        return findings

    try:
        email_message = Parser(policy=policy.default).parsestr(raw_email)
    except Exception:
        findings.append(
            create_finding(
                indicator="email_parse_failure",
                severity="medium",
                confidence=1.0,
                description="Email could not be parsed reliably.",
                evidence="The email parser encountered an error.",
            )
        )
        return findings

    def add(indicator, severity, confidence, description, evidence):
        findings.append(
            create_finding(
                indicator=indicator,
                severity=severity,
                confidence=confidence,
                description=description,
                evidence=evidence,
            )
        )

    # 1. Sender inspection
    from_header = email_message.get("From", "")
    reply_to_header = email_message.get("Reply-To", "")

    sender_name, sender_address = parseaddr(str(from_header))
    reply_name, reply_address = parseaddr(str(reply_to_header))

    sender_domain = (
        sender_address.rsplit("@", 1)[-1].lower()
        if "@" in sender_address else ""
    )

    reply_domain = (
        reply_address.rsplit("@", 1)[-1].lower()
        if "@" in reply_address else ""
    )

    if not sender_address:
        add(
            "missing_or_invalid_sender",
            "medium",
            0.95,
            "Email has a missing or invalid sender address.",
            f"From header: {from_header}",
        )

    # 2. Reply-To mismatch
    if sender_domain and reply_domain and sender_domain != reply_domain:
        add(
            "reply_to_domain_mismatch",
            "high",
            0.90,
            "Reply-To address uses a different domain from the sender.",
            f"From domain: {sender_domain}; Reply-To domain: {reply_domain}",
        )

    # 3. Display-name impersonation heuristic
    trusted_brand_terms = {
        "paypal",
        "microsoft",
        "google",
        "apple",
        "amazon",
        "facebook",
        "netflix",
        "bank",
    }

    if sender_name and sender_domain:
        display_name = sender_name.lower()

        matched_brands = [
            brand for brand in trusted_brand_terms
            if brand in display_name and brand not in sender_domain
        ]

        if matched_brands:
            add(
                "possible_display_name_spoofing",
                "high",
                0.85,
                "Sender display name contains a brand name not reflected in its email domain.",
                f"Display name: {sender_name}; Domain: {sender_domain}",
            )

    # 4. Authentication results
    authentication_results = " ".join(
        str(value)
        for value in email_message.get_all("Authentication-Results", [])
    ).lower()

    if authentication_results:
        for mechanism in ("spf", "dkim", "dmarc"):
            if re.search(
                rf"\b{mechanism}\s*=\s*fail\b",
                authentication_results,
            ):
                add(
                    f"{mechanism}_authentication_failure",
                    "high",
                    0.90,
                    f"Email authentication reports a {mechanism.upper()} failure.",
                    f"Authentication-Results contains {mechanism}=fail.",
                )

    else:
        add(
            "authentication_results_missing",
            "info",
            0.65,
            "No Authentication-Results header was found.",
            "SPF, DKIM and DMARC results could not be established from this header.",
        )

    # 5. Email body extraction
    body_parts = []
    attachment_names = []

    for part in email_message.walk():
        if part.is_multipart():
            continue

        filename = part.get_filename()

        if filename:
            attachment_names.append(filename)
            continue

        content_type = part.get_content_type()

        if content_type in {"text/plain", "text/html"}:
            try:
                content = part.get_content()

                if isinstance(content, str):
                    body_parts.append(content)
            except Exception:
                continue

    body = "\n".join(body_parts)

    # 6. Analyse social engineering language
    findings.extend(analyze_message(body))

    # 7. Inspect embedded links
    urls = _extract_urls(body)

    for url in urls[:50]:
        findings.extend(analyze_url(url))

    if len(urls) > 50:
        add(
            "email_url_analysis_limit",
            "info",
            1.0,
            "Email contains more URLs than the analysis limit.",
            f"Detected {len(urls)} URLs; first 50 were inspected.",
        )

    # 8. Dangerous attachment extensions
    for filename in attachment_names:
        extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

        if extension in DANGEROUS_ATTACHMENTS:
            add(
                "potentially_dangerous_attachment",
                "high",
                0.95,
                "Email contains an attachment with a potentially dangerous file extension.",
                f"Attachment filename: {filename}",
            )

    return findings
