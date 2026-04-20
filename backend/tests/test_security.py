from app.security import create_access_token, decode_token


def test_access_token_contains_expected_claims() -> None:
    token = create_access_token(subject="123", role="super_admin", school_id=None)
    payload = decode_token(token)
    assert payload["sub"] == "123"
    assert payload["role"] == "super_admin"
    assert payload["type"] == "access"
    assert "jti" in payload

