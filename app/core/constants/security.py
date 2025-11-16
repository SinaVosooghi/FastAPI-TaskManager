# app/core/constants/security.py
"""Security-related constants: JWT claims, token types, encoding."""


class JWTClaim:
    """JWT token claim names."""
    
    EXP = "exp"
    SUB = "sub"
    USERNAME = "username"


class TokenType:
    """Token type values."""
    
    BEARER = "bearer"


class Encoding:
    """Character encoding constants."""
    
    UTF8 = "utf-8"

