# app/api/v1/chatbot/services/maestro_agent.py
# -*- coding: utf-8 -*-
"""
Backwards-compatible shim.

Old path:
    app.api.v1.chatbot.services.maestro_agent

New home:
    app.api.v1.chatbot.services.maestro.maestro_agent
"""

from .maestro.maestro_agent import *  # noqa: F401,F403
