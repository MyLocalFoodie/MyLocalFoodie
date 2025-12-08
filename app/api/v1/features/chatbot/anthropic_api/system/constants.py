"""
Maestro AI Chat Constants

Application constants and defaults.
"""
import os

# Paths - Navigate from chatbot/anthropic_api/system/ to chatbot/personas/
PERSONAS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    'personas'
)

# Message Roles
ROLE_USER = 'user'
ROLE_ASSISTANT = 'assistant'

# SSE Event Types
SSE_EVENT_MESSAGE = 'message'
SSE_EVENT_DONE = 'done'
SSE_EVENT_ERROR = 'error'

# Default Values
DEFAULT_CONVERSATION_LIMIT = 50
DEFAULT_RAG_RESULTS = 5
