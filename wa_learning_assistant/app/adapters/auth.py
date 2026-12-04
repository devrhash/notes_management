"""Checks the access tokens that Supabase Auth gives to the web app after sign-in.

Supabase signs tokens in one of two ways:
- New projects: asymmetric signing keys (ES256 or RS256). We get the public keys from the project's JWKS URL.
- Older projects: one shared secret (HS256), the "Legacy JWT secret" in the dashboard.
Both are accepted; the token's header says which one it uses.
"""
from __future__ import annotations

import jwt

from app.interfaces import Identity, InvalidToken

_ASYMMETRIC = ("ES256", "RS256", "EdDSA")


class SupabaseTokenVerifier:
    def __init__(self, supabase_url: str = "", jwt_secret: str = "", jwks_client: jwt.PyJWKClient | None = None):
        self.base = supabase_url.rstrip("/")
        self.jwt_secret = jwt_secret
        self.issuer = f"{self.base}/auth/v1" if self.base else None
        self._jwks = jwks_client
        if not self.base and not self.jwt_secret:
            raise ValueError("Set SUPABASE_URL (and SUPABASE_JWT_SECRET for a project with a legacy secret)")

    @property
    def jwks(self) -> jwt.PyJWKClient:
        if self._jwks is None:
            if not self.base:
                raise InvalidToken("SUPABASE_URL is not set, so asymmetric tokens cannot be checked")
            # Keys are cached in memory, so most requests make no network call.
            self._jwks = jwt.PyJWKClient(f"{self.issuer}/.well-known/jwks.json", cache_keys=True, lifespan=3600)
        return self._jwks

    def verify(self, token: str) -> Identity:
        if not token:
            raise InvalidToken("No token")
        try:
            alg = jwt.get_unverified_header(token).get("alg")
            if alg == "HS256":
                if not self.jwt_secret:
                    raise InvalidToken("HS256 token, but SUPABASE_JWT_SECRET is not set")
                key = self.jwt_secret
            elif alg in _ASYMMETRIC:
                key = self.jwks.get_signing_key_from_jwt(token).key
            else:
                raise InvalidToken(f"Token algorithm {alg!r} is not accepted")
            claims = jwt.decode(token, key, algorithms=[alg], audience="authenticated", issuer=self.issuer,
                                options={"require": ["exp", "sub", "aud"]})
        except jwt.PyJWTError as e:
            raise InvalidToken(str(e)) from e
        if claims.get("role") != "authenticated" or not claims.get("email"):
            raise InvalidToken("Not a signed-in user")
        meta = claims.get("user_metadata") or {}
        name = meta.get("full_name") or meta.get("name") or ""
        return Identity(user_id=str(claims["sub"]), email=str(claims["email"]).lower(), display_name=str(name)[:120])
