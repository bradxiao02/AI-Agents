import re


URGENT_TERMS = {
    "urgent",
    "immediately",
    "suspended",
    "expire",
    "expires",
    "act now",
    "limited time",
    "within 24 hours",
    "final warning",
}

CREDENTIAL_TERMS = {
    "password",
    "login",
    "sign in",
    "verify your account",
    "credentials",
    "authentication",
    "one-time password",
    "otp",
    "pin",
}

FINANCIAL_TERMS = {
    "bank account",
    "payment",
    "invoice",
    "refund",
    "transaction",
    "credit card",
    "billing",
    "wire transfer",
}

IMPERSONATION_TERMS = {
    "customer support",
    "security team",
    "IT department",
    "administrator",
    "help desk",
    "account department",
}


def extract_text_features(text: str) -> dict:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text content cannot be empty.")

    normalised = text.lower()

    words = re.findall(r"\b\w+\b", normalised)
    urls = re.findall(
        r"https?://[^\s<>\"']+|www\.[^\s<>\"']+",
        normalised,
    )

    email_addresses = re.findall(
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        text,
        flags=re.IGNORECASE,
    )

    features = {
        "character_count": len(text),
        "word_count": len(words),
        "uppercase_count": sum(char.isupper() for char in text),
        "exclamation_count": text.count("!"),
        "question_count": text.count("?"),
        "url_count": len(urls),
        "email_address_count": len(email_addresses),
        "urgent_term_count": sum(
            term in normalised for term in URGENT_TERMS
        ),
        "credential_term_count": sum(
            term in normalised for term in CREDENTIAL_TERMS
        ),
        "financial_term_count": sum(
            term in normalised for term in FINANCIAL_TERMS
        ),
        "impersonation_term_count": sum(
            term.lower() in normalised
            for term in IMPERSONATION_TERMS
        ),
        "has_money_symbol": int(
            any(symbol in text for symbol in ("$", "€", "£", "KSh"))
        ),
        "has_all_caps_word": int(
            bool(re.search(r"\b[A-Z]{4,}\b", text))
        ),
    }

    return features