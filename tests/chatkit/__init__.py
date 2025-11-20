# -*- coding: utf-8 -*-
# ============================================================================
#                      tests/chatkit/__init__.py
#                    ChatKit Test Package Initialization
# ============================================================================
"""
ChatKit integration test package for MyLocalFoodie.

Provides comprehensive test coverage for:
- ChatKit API endpoint tests (test_chatkit_api.py)
- ChatKit configuration management tests (test_chatkit_config.py)
- Shared fixtures and mocks (conftest.py)

Run all tests with:
    pytest tests/chatkit/ -v

Run specific test file:
    pytest tests/chatkit/test_chatkit_api.py -v
    pytest tests/chatkit/test_chatkit_config.py -v
"""

__all__ = [
    'test_chatkit_api',
    'test_chatkit_config',
]
