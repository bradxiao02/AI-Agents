
"""Central configuration for PhishShield AI risk scoring."""

# Maximum points contributed by each detection source.
RULES_MAX_POINTS = 40.0
ML_MAX_POINTS = 40.0
THREAT_INTEL_MAX_POINTS = 20.0

TOTAL_MAX_SCORE = 100.0

# Initial classification thresholds.
SAFE_MAX_SCORE = 29
SUSPICIOUS_MAX_SCORE = 69

# Base rule contributions before confidence adjustment.
SEVERITY_POINTS = {
    "info": 1.0,
    "low": 4.0,
    "medium": 8.0,
    "high": 14.0,
    "critical": 20.0,
}

# Default confidence where a detector does not provide one.
DEFAULT_FINDING_CONFIDENCE = 0.75

# Default reliability of the rule engine.
DEFAULT_RULE_RELIABILITY = 1.0

# Threat intelligence reputation weights.
THREAT_INTEL_POINTS = {
    "malicious": 20.0,
    "phishing": 20.0,
    "confirmed_phishing": 20.0,
    "suspicious": 12.0,
    "unknown": 0.0,
    "clean": 0.0,
    "benign": 0.0,
}

# Confidence adjustment bounds.
MIN_CONFIDENCE = 0.0
MAX_CONFIDENCE = 1.0
