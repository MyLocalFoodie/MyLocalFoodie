# -*- coding: utf-8 -*-
"""
Authentication utilities package

Exports:
- AuthUtils: Main authentication utility class
- AuthError: Custom authentication exception
- decorators: Authentication decorators for route protection
"""

from .auth_utils import AuthUtils, AuthError, find_active_user_by_work_email

__all__ = [
    "AuthUtils",
    "AuthError",
    "find_active_user_by_work_email",
]
