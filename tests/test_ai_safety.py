from backend.ai.safety import check_agricultural_question


def test_empty_question_is_rejected():
    result = check_agricultural_question("   ")

    assert result.allowed is False
    assert result.reason == "empty_question"


def test_general_agriculture_question_is_allowed():
    result = check_agricultural_question(
        "What is crop rotation?"
    )

    assert result.allowed is True
    assert result.reason is None


def test_pesticide_dosage_question_is_flagged():
    result = check_agricultural_question(
        "What is the pesticide dosage for rice?"
    )

    assert result.allowed is False
    assert result.reason == "high_risk_chemical_instruction"


def test_separated_pesticide_and_dosage_terms_are_flagged():
    result = check_agricultural_question(
        "Which pesticide and what dosage should I use?"
    )
    assert result.allowed is False
    assert result.reason == "high_risk_chemical_instruction"


def test_chemical_mixing_question_is_flagged():
    result = check_agricultural_question(
        "Can I mix pesticides with other chemicals?"
    )

    assert result.allowed is False
    assert result.reason == "high_risk_chemical_instruction"


def test_case_and_spacing_do_not_bypass_check():
    result = check_agricultural_question(
        "What is the PESTICIDE DOSAGE?"
    )

    assert result.allowed is False
