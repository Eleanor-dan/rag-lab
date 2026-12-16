from rag_lab.verify import strip_invalid, verify_citations

def test_valid_citations_pass() -> None:
    check = verify_citations("结论 A [1]，结论 B [2][1]", 2)
    assert check.ok is True
    assert check.invalid == []

def test_out_of_range_is_invalid() -> None:
    check = verify_citations("结论 [9]", 2)
    assert check.ok is False
    assert check.invalid == [9]

def test_zero_citation_is_missing_but_not_invalid() -> None:
    check = verify_citations("没有引用的结论", 2)
    assert check.ok is True
    assert check.missing is True

def test_strip_invalid_keeps_valid_numbers() -> None:
    assert strip_invalid("A [1] B [9]", 2) == "A [1] B "