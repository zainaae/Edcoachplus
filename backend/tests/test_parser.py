from app.whatsapp.parser import parse_inbound


def test_plain_text():
    msg = parse_inbound({"from": "+111", "text": "hi"})
    assert msg.phone == "+111"
    assert msg.text == "hi"
    assert msg.interactive_row_id is None


def test_dict_text_body():
    msg = parse_inbound({"from": "+111", "text": {"body": "x"}})
    assert msg.text == "x"


def test_interactive_list_reply_row_id():
    msg = parse_inbound(
        {"from": "+111", "interactive": {"list_reply": {"id": "topic_42", "title": "Quadratic"}}}
    )
    assert msg.interactive_row_id == "topic_42"
    assert msg.text is None


def test_contacts_wa_id_fallback():
    msg = parse_inbound({"contacts": [{"wa_id": "+222"}], "text": "hi"})
    assert msg.phone == "+222"


def test_from_fallback():
    msg = parse_inbound({"from": "+333", "text": "hi"})
    assert msg.phone == "+333"


def test_unknown_phone_defaults():
    msg = parse_inbound({"text": "hi"})
    assert msg.phone == "unknown"
