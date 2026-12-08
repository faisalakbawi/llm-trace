from llm_trace.redact import redact


def test_email():
    assert redact("mail me at sara@example.com please") == \
        "mail me at [EMAIL-REDACTED] please"


def test_card():
    out = redact("card 4111 1111 1111 1111 here")
    assert "4111" not in out and "[CARD-REDACTED]" in out


def test_iban():
    out = redact("iban IT60 X054 2811 1010 0000 0123 456")
    assert "X054" not in out


def test_no_false_positive_on_short_numbers():
    assert redact("order 1042 shipped") == "order 1042 shipped"
