from app.rule_engine import (
    evaluate_contract,
    apply_verification_status,
)


def test_missing_confidentiality():
    result = evaluate_contract({
        "confidentiality": None,
        "termination": None,
    })

    assert result["findings"][0]["risk"] == "High"
    assert result["findings"][0]["status"] == "Missing"


def test_confidentiality_obligation():
    result = evaluate_contract({
        "confidentiality": (
            "The parties shall protect confidential information."
        ),
        "termination": None,
    })

    assert result["findings"][0]["risk"] == "Low"


def test_eight_findings():
    result = evaluate_contract({
        "confidentiality": None,
        "termination": None,
    })

    assert len(result["findings"]) == 8


def test_unverified_clause():
    evaluation = evaluate_contract({
        "confidentiality": None,
        "termination": None,
    })

    verification = {
        "confidentiality": "unverified",
    }

    result = apply_verification_status(
        evaluation,
        verification,
    )

    assert result["findings"][0]["risk"] == "Medium"
    assert result["findings"][0]["status"] == "Review Required"


def test_overall_risk():
    result = evaluate_contract({
        "confidentiality": None,
        "termination": None,
    })

    assert result["overall_risk"] == "High"