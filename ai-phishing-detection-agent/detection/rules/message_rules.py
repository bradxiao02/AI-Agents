
"""Social engineering and suspicious message detection."""

import re

from detection.findings import create_finding


PATTERNS = [
    {
        "indicator": "credential_request",
        "patterns": [
            r"\benter your password\b",
            r"\bconfirm your password\b",
            r"\bverify your password\b",
            r"\bshare your password\b",
            r"\bprovide your login credentials\b",
            r"\bconfirm your login details\b",
        ],
        "severity": "high",
        "confidence": 0.95,
        "description": "Message requests sensitive login credentials.",
    },
    {
        "indicator": "financial_information_request",
        "patterns": [
            r"\bprovide your card details\b",
            r"\bshare your bank details\b",
            r"\bconfirm your account number\b",
            r"\bsend your cvv\b",
            r"\bverify your banking information\b",
        ],
        "severity": "high",
        "confidence": 0.95,
        "description": "Message requests sensitive financial information.",
    },
    {
        "indicator": "urgent_action_language",
        "patterns": [
            r"\bact immediately\b",
            r"\burgent action required\b",
            r"\bwithin 24 hours\b",
            r"\bimmediate action\b",
            r"\baccount will be suspended\b",
            r"\baccount will be blocked\b",
            r"\blast warning\b",
        ],
        "severity": "medium",
        "confidence": 0.85,
        "description": "Message uses urgency or threatened consequences to encourage action.",
    },
    {
        "indicator": "prize_or_reward_lure",
        "patterns": [
            r"\byou have won\b",
            r"\bclaim your prize\b",
            r"\bfree reward\b",
            r"\bcongratulations.*winner\b",
            r"\bclaim your gift\b",
        ],
        "severity": "medium",
        "confidence": 0.85,
        "description": "Message contains prize or reward language commonly used in scams.",
    },
    {
        "indicator": "impersonation_language",
        "patterns": [
            r"\bIT support team\b",
            r"\bsecurity department\b",
            r"\bhelpdesk administrator\b",
            r"\bwe are from your bank\b",
            r"\baccount verification team\b",
        ],
        "severity": "medium",
        "confidence": 0.75,
        "description": "Message claims to represent an organisation or support team.",
    },
    {
        "indicator": "payment_pressure",
        "patterns": [
            r"\bpay immediately\b",
            r"\btransfer funds now\b",
            r"\bpayment required to release\b",
            r"\bpay to avoid suspension\b",
            r"\bsend money urgently\b",
        ],
        "severity": "high",
        "confidence": 0.90,
        "description": "Message pressures the recipient to make a payment or transfer.",
    },
]


def analyze_message(message: str) -> list[dict]:
    """Analyse message text for social-engineering indicators."""

    findings = []

    if not isinstance(message, str) or not message.strip():
        return findings

    if len(message) > 100_000:
        message = message[:100_000]

    normalized = re.sub(r"\s+", " ", message).lower()

    for rule in PATTERNS:
        matched = [
            pattern
            for pattern in rule["patterns"]
            if re.search(pattern, normalized, re.IGNORECASE)
        ]

        if not matched:
            continue

        findings.append(
            create_finding(
                indicator=rule["indicator"],
                severity=rule["severity"],
                confidence=rule["confidence"],
                description=rule["description"],
                evidence=(
                    f"Matched {len(matched)} pattern(s) for "
                    f"{rule['indicator']}."
                ),
            )
        )

    # Excessive uppercase text
    letters = [char for char in message if char.isalpha()]

    if len(letters) >= 30:
        uppercase_ratio = (
            sum(char.isupper() for char in letters) / len(letters)
        )

        if uppercase_ratio >= 0.65:
            findings.append(
                create_finding(
                    indicator="excessive_uppercase",
                    severity="low",
                    confidence=0.70,
                    description="Message uses an unusually high proportion of uppercase letters.",
                    evidence=f"Uppercase ratio: {uppercase_ratio:.2%}",
                )
            )

    # Multiple exclamation marks
    exclamation_count = message.count("!")

    if exclamation_count >= 5:
        findings.append(
            create_finding(
                indicator="excessive_exclamation_marks",
                severity="low",
                confidence=0.70,
                description="Message contains excessive exclamation marks.",
                evidence=f"Count: {exclamation_count}",
            )
        )

    # Embedded URLs
    urls = re.findall(
        r"https?://[^\s<>\"']+",
        message,
        flags=re.IGNORECASE,
    )

    if urls:
        findings.append(
            create_finding(
                indicator="message_contains_urls",
                severity="info",
                confidence=1.0,
                description="Message contains one or more URLs requiring inspection.",
                evidence=f"URL count: {len(urls)}",
            )
        )

    return findings
