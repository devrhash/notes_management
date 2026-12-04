import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from app.adapters.auth import SupabaseTokenVerifier
from app.interfaces import InvalidToken

URL = "https://abcd.supabase.co"
SECRET = "test-secret-that-is-long-enough-for-hs256"


def claims(**over):
    base = {"sub": "user-1", "email": "Ann@Example.com", "role": "authenticated", "aud": "authenticated",
            "iss": f"{URL}/auth/v1", "exp": int(time.time()) + 600, "user_metadata": {"full_name": "Ann"}}
    base.update(over)
    return {k: v for k, v in base.items() if v is not None}


def hs256(**over):
    return jwt.encode(claims(**over), SECRET, algorithm="HS256")


def test_legacy_secret_token_is_accepted():
    who = SupabaseTokenVerifier(URL, SECRET).verify(hs256())
    assert (who.user_id, who.email, who.display_name) == ("user-1", "ann@example.com", "Ann")


@pytest.mark.parametrize("over", [
    {"exp": int(time.time()) - 10},  # expired
    {"aud": "other"},
    {"iss": "https://evil.supabase.co/auth/v1"},
    {"role": "anon"},  # the public key itself, not a user
    {"email": None},
    {"sub": None},
])
def test_bad_tokens_are_refused(over):
    with pytest.raises(InvalidToken):
        SupabaseTokenVerifier(URL, SECRET).verify(hs256(**over))


def test_wrong_secret_and_junk_are_refused():
    v = SupabaseTokenVerifier(URL, SECRET)
    with pytest.raises(InvalidToken):
        v.verify(jwt.encode(claims(), "another-secret-that-is-long-enough!!", algorithm="HS256"))
    for junk in ("", "abc", "a.b.c"):
        with pytest.raises(InvalidToken):
            v.verify(junk)


def test_hs256_needs_the_secret():
    with pytest.raises(InvalidToken):
        SupabaseTokenVerifier(URL).verify(hs256())


def test_asymmetric_token_is_checked_with_the_jwks_key():
    key = ec.generate_private_key(ec.SECP256R1())

    class FakeJwks:
        def get_signing_key_from_jwt(self, token):
            return type("K", (), {"key": key.public_key()})()

    token = jwt.encode(claims(), key, algorithm="ES256", headers={"kid": "k1"})
    assert SupabaseTokenVerifier(URL, jwks_client=FakeJwks()).verify(token).user_id == "user-1"

    other = ec.generate_private_key(ec.SECP256R1())
    forged = jwt.encode(claims(), other, algorithm="ES256", headers={"kid": "k1"})
    with pytest.raises(InvalidToken):
        SupabaseTokenVerifier(URL, jwks_client=FakeJwks()).verify(forged)


def test_unsigned_token_is_refused():
    token = jwt.encode(claims(), None, algorithm="none")
    with pytest.raises(InvalidToken):
        SupabaseTokenVerifier(URL, SECRET).verify(token)


def test_verifier_needs_some_configuration():
    with pytest.raises(ValueError, match="SUPABASE_URL"):
        SupabaseTokenVerifier()
