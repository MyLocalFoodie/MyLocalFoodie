# -*- coding: utf-8 -*-
"""
Google OAuth Utility Functions
==============================

Handles validation of Google ID tokens and extraction of user profile information.
Uses the modern google-auth library for secure verification.
"""

from __future__ import annotations
import logging
from typing import Any, Dict, Optional

from google.oauth2 import id_token
from google.auth.transport import requests
from app.config.auth.google_oauth_config import GoogleOAuthConfig

logger = logging.getLogger(__name__)

def validate_google_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Validate a Google ID token and return the user's profile information.
    
    Args:
        token: The ID token string received from the client.
        
    Returns:
        A dictionary containing user profile information if valid, else None.
        Profile keys: 'sub' (openId), 'email', 'name', 'picture', etc.
    """
    if not token:
        logger.error("No token provided for validation")
        return None

    try:
        # Specify the CLIENT_ID of the app that accesses the backend:
        client_id = GoogleOAuthConfig.GOOGLE_CLIENT_ID
        if not client_id:
            logger.error("GOOGLE_CLIENT_ID not configured in GoogleOAuthConfig")
            return None

        # Verify the ID token
        # id_token.verify_oauth2_token throws ValueError if the token is invalid
        idinfo = id_token.verify_oauth2_token(token, requests.Request(), client_id)

        # ID token is valid. Get the user's Google Account ID from the decoded token.
        # The 'sub' field is the unique Google ID.
        # We also want to ensure the issuer is Google.
        if idinfo['iss'] not in ['accounts.google.com', 'https://accounts.google.com']:
            logger.error(f"Wrong issuer: {idinfo['iss']}")
            return None

        # Add convenience fields for MyLocalFoodie compatibility
        idinfo['openId'] = idinfo.get('sub')
        idinfo['loginMethod'] = 'google'
        
        # Log success (avoid logging sensitive info)
        logger.info(f"Successfully validated Google token for user: {idinfo.get('email')}")
        
        return idinfo

    except ValueError as e:
        # Invalid token
        logger.error(f"Invalid Google ID token: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error validating Google token: {str(e)}")
        return None
