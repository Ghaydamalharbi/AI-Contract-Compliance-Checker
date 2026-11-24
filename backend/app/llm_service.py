import os
import json
import re

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# Supported contract clause categories
CLAUSE_KEYS = (
    "confidentiality",
    "termination",
    "payment_terms",
    "governing_law",
    "data_protection",
    "penalties",
    "vat",
    "sla",
)


def normalize_text(text: str) -> str:
    """
    Normalize whitespace and punctuation spacing
    before comparing extracted clauses with source text.
    """
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)

    return text.strip()


def validate_extracted_clauses(
    contract_text: str,
    clauses: dict
) -> dict:
    """
    Verify that extracted clauses appear in the source contract.

    Missing clauses remain None.
    Unverified clauses are marked for manual review.
    """

    if not isinstance(clauses, dict):
        raise ValueError(
            "AI response must be a JSON object."
        )

    expected_keys = set(CLAUSE_KEYS)

    if set(clauses.keys()) != expected_keys:
        raise ValueError(
            "AI response contains unexpected or missing keys."
        )

    normalized_source = normalize_text(
        contract_text
    ).casefold()

    validated = {}
    verification = {}

    for clause_name in CLAUSE_KEYS:
        clause_text = clauses[clause_name]

        if clause_text is None:
            validated[clause_name] = None
            verification[clause_name] = "not_extracted"
            continue

        if (
            not isinstance(clause_text, str)
            or not clause_text.strip()
        ):
            raise ValueError(
                f"Invalid clause value for {clause_name}."
            )

        normalized_clause = normalize_text(
            clause_text
        )

        if normalized_clause.casefold() in normalized_source:
            validated[clause_name] = clause_text
            verification[clause_name] = "verified"

        else:
            validated[clause_name] = None
            verification[clause_name] = "unverified"

    return {
        "clauses": validated,
        "verification": verification
    }


def extract_contract_clauses(
    contract_text: str
) -> dict:
    """
    Extract and verify eight contract clause categories.

    The AI must return verbatim excerpts only.
    This function does not provide legal advice.
    """

    if not contract_text or not contract_text.strip():
        raise ValueError(
            "Contract text cannot be empty."
        )

    response = client.responses.create(
        model="gpt-4.1-mini",
        instructions=(
            "You are a contract clause extraction assistant. "
            "Extract only information explicitly present "
            "in the supplied contract. "
            "Do not provide legal advice. "

            "Return a valid JSON object with exactly "
            "these eight keys: "

            "'confidentiality', "
            "'termination', "
            "'payment_terms', "
            "'governing_law', "
            "'data_protection', "
            "'penalties', "
            "'vat', "
            "'sla'. "

            "Definitions: "
            "confidentiality means confidentiality obligations; "
            "termination means contract termination conditions; "
            "payment_terms means payment obligations and deadlines; "
            "governing_law means the law governing the agreement; "
            "data_protection means personal data protection obligations; "
            "penalties means contractual penalties or liquidated damages; "
            "vat means value-added tax provisions; "
            "sla means service level commitments. "

            "Each value must be a verbatim, contiguous excerpt "
            "from the contract, or null if no relevant clause "
            "is found. "

            "Preserve the original wording and punctuation. "
            "Do not paraphrase, summarize, or invent text. "
            "Do not include markdown or explanations."
        ),
        input=contract_text,
    )

    raw_clauses = json.loads(
        response.output_text
    )

    return validate_extracted_clauses(
        contract_text,
        raw_clauses
    )