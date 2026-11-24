import re


def evaluate_contract(clauses: dict) -> dict:
    """
    Evaluate contract clauses using deterministic compliance rules.

    Risk classification is based on predefined prototype criteria.
    This system does not provide legal advice.
    """

    findings = []

    # Rule 1: Confidentiality
    confidentiality = clauses.get("confidentiality")

    if not confidentiality or not confidentiality.strip():
        findings.append({
            "rule_id": "CONF-001",
            "clause": "Confidentiality",
            "risk": "High",
            "status": "Missing",
            "reason": "Confidentiality clause is missing.",
            "evidence": None
        })

    else:
        text = confidentiality.lower()

        obligation_pattern = (
            r"\b(?:must|shall|agree[s]? to|required to)\s+"
            r"(?:protect|maintain|keep|safeguard|not disclose)\b"
        )

        exception_pattern = (
            r"\b(?:not required|no obligation|may disclose|"
            r"without restriction|need not)\b"
        )

        if (
            re.search(obligation_pattern, text)
            and not re.search(exception_pattern, text)
        ):
            findings.append({
                "rule_id": "CONF-003",
                "clause": "Confidentiality",
                "risk": "Low",
                "status": "Found",
                "reason": "An explicit confidentiality obligation was detected.",
                "evidence": confidentiality
            })

        else:
            findings.append({
                "rule_id": "CONF-002",
                "clause": "Confidentiality",
                "risk": "Medium",
                "status": "Review Required",
                "reason": "A clear confidentiality obligation could not be confirmed.",
                "evidence": confidentiality
            })

    # Rule 2: Termination
    termination = clauses.get("termination")

    if not termination or not termination.strip():
        findings.append({
            "rule_id": "TERM-001",
            "clause": "Termination",
            "risk": "High",
            "status": "Missing",
            "reason": "Termination clause is missing.",
            "evidence": None
        })

    else:
        text = termination.lower()

        no_notice_pattern = (
            r"\b(?:without\s+(?:prior\s+|written\s+)*notice|"
            r"no notice|notice (?:is )?not required)\b"
        )

        notice_period_pattern = (
            r"\b[1-9]\d*\s*[- ]?\s*"
            r"(?:business\s+|calendar\s+)?"
            r"(?:day[s]?|week[s]?|month[s]?|year[s]?)"
            r"(?:['’])?\s+(?:(?:prior|written|advance)\s+)*notice\b"
        )

        if re.search(no_notice_pattern, text):
            findings.append({
                "rule_id": "TERM-002",
                "clause": "Termination",
                "risk": "High",
                "status": "Risk Detected",
                "reason": "Termination without notice was detected.",
                "evidence": termination
            })

        elif re.search(notice_period_pattern, text):
            findings.append({
                "rule_id": "TERM-004",
                "clause": "Termination",
                "risk": "Low",
                "status": "Found",
                "reason": "A specific notice period was detected.",
                "evidence": termination
            })

        else:
            findings.append({
                "rule_id": "TERM-003",
                "clause": "Termination",
                "risk": "Medium",
                "status": "Review Required",
                "reason": "A specific notice period could not be confirmed.",
                "evidence": termination
            })
    # Evaluate the six additional clause categories
    findings.extend(evaluate_additional_clauses(clauses))
    # Overall risk aggregation
    risk_levels = [item["risk"] for item in findings]

    if "High" in risk_levels:
        overall_risk = "High"
    elif "Medium" in risk_levels:
        overall_risk = "Medium"
    else:
        overall_risk = "Low"

    return {
        "overall_risk": overall_risk,
        "findings": findings
    }

def evaluate_additional_clauses(clauses: dict) -> list:
    """
    Evaluate additional contract clauses using prototype rules.

    These rules identify potential review priorities.
    They do not determine legal compliance.
    """

    findings = []

    additional_clauses = {
        "payment_terms": ("Payment Terms", "PAY"),
        "governing_law": ("Governing Law", "LAW"),
        "data_protection": ("Data Protection", "DATA"),
        "penalties": ("Penalties", "PEN"),
        "vat": ("VAT", "VAT"),
        "sla": ("Service Level Agreement", "SLA"),
    }

    for key, (clause_name, prefix) in additional_clauses.items():
        clause_text = clauses.get(key)

        if not isinstance(clause_text, str) or not clause_text.strip():
            findings.append({
                "rule_id": f"{prefix}-001",
                "clause": clause_name,
                "risk": "Medium",
                "status": "Review Required",
                "reason": (
                    f"No {clause_name.lower()} provision was extracted. "
                    "Manual review is recommended to determine "
                    "whether this provision is applicable."
                ),
                "evidence": None
            })

        else:
            findings.append({
                "rule_id": f"{prefix}-002",
                "clause": clause_name,
                "risk": "Low",
                "status": "Found",
                "reason": (
                    f"A {clause_name.lower()} provision was identified. "
                    "Its adequacy has not been verified."
                ),
                "evidence": clause_text
            })

    return findings

def apply_verification_status(
    evaluation: dict,
    verification: dict
) -> dict:
    """
    Adjust findings when AI extraction could not be verified.

    An unverified extraction must not be treated as
    confirmed evidence that a contractual clause is missing.
    """

    clause_names = {
        "Confidentiality": "confidentiality",
        "Termination": "termination",
        "Payment Terms": "payment_terms",
        "Governing Law": "governing_law",
        "Data Protection": "data_protection",
        "Penalties": "penalties",
        "VAT": "vat",
        "Service Level Agreement": "sla",
    }

    findings = []

    for finding in evaluation["findings"]:
        updated = finding.copy()

        clause_key = clause_names.get(updated["clause"])

        if verification.get(clause_key) == "unverified":
            updated["risk"] = "Medium"
            updated["status"] = "Review Required"
            updated["reason"] = (
                "AI extracted a potential clause, but its text "
                "could not be verified against the original contract. "
                "Manual review is required."
            )
            updated["evidence"] = None

        findings.append(updated)

    risk_levels = [item["risk"] for item in findings]

    if "High" in risk_levels:
        overall_risk = "High"
    elif "Medium" in risk_levels:
        overall_risk = "Medium"
    else:
        overall_risk = "Low"

    return {
        "overall_risk": overall_risk,
        "findings": findings
    }