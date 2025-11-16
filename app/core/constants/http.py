# app/core/constants/http.py
"""HTTP headers and CORS settings constants."""


class HttpHeader:
    """HTTP header names."""
    
    X_REQUEST_ID = "X-Request-ID"
    WWW_AUTHENTICATE = "WWW-Authenticate"
    BEARER = "Bearer"


class CORS:
    """CORS-related constants."""
    
    ALLOW_ALL = "*"

