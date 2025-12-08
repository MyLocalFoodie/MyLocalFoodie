"""
Anthropic API Integration Module for Maestro AI Chat

This module provides the core implementation for the Maestro AI Chat feature with
**Amazon Bedrock Knowledge Base RAG (Retrieval-Augmented Generation)** integration.

Architecture:
- Amazon Bedrock Knowledge Bases for context retrieval (RAG)
- Amazon Bedrock Converse API for LLM inference with Claude models
- Server-Sent Events (SSE) for real-time streaming responses
- MongoDB for persistent conversation history
- Persona-driven system prompts for specialized domain expertise

Components:
- models: MongoDB data models for conversations and messages
- services:
  * bedrock_service: Amazon Bedrock RAG retrieval + LLM streaming
  * persona_service: Load and validate persona definitions
  * chat_service: Conversation orchestration with RAG context injection
  * stream_service: SSE formatting for real-time responses
- blueprints: Flask API endpoints for chat and message operations
- routes: Simple routes for personas and health checks
- utils: Utility functions for streaming, formatting, and validation

RAG Flow:
1. User sends message
2. Query Bedrock Knowledge Base for relevant context chunks
3. Inject context into persona-specific system prompt
4. Stream LLM response via Bedrock Converse API
5. Store complete response with metadata (sources, latency)
"""

__version__ = "1.0.0"
__bedrock_integration__ = True
