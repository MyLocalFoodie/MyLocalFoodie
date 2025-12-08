"""
Maestro AI Chat Configuration

Amazon Bedrock and application settings for the chat feature.
"""
import os


class MaestroConfig:
    """Configuration for Maestro AI Chat with Amazon Bedrock."""

    # Amazon Bedrock Configuration
    AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')

    # Bedrock Knowledge Base (RAG)
    BEDROCK_KB_ID = os.getenv('BEDROCK_KB_ID')

    # Bedrock Model Configuration
    BEDROCK_MODEL_ID = os.getenv('BEDROCK_MODEL_ID', 'anthropic.claude-3-sonnet-20240229-v1:0')
    BEDROCK_MAX_TOKENS = int(os.getenv('BEDROCK_MAX_TOKENS', 4096))
    BEDROCK_TEMPERATURE = float(os.getenv('BEDROCK_TEMPERATURE', 0.7))

    # Rate Limiting
    RATE_LIMIT_MESSAGES = int(os.getenv('MAESTRO_RATE_LIMIT_MESSAGES', 10))  # per minute
    RATE_LIMIT_CONVERSATIONS = int(os.getenv('MAESTRO_RATE_LIMIT_CONVERSATIONS', 5))  # per minute

    # Message Constraints
    MAX_MESSAGE_LENGTH = int(os.getenv('MAESTRO_MAX_MESSAGE_LENGTH', 4000))
    MAX_CONVERSATION_HISTORY = int(os.getenv('MAESTRO_MAX_HISTORY', 10))  # messages to include in context
