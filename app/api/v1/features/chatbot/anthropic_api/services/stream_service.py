"""StreamService - SSE formatting for real-time responses"""
import json
import logging
from typing import Iterator, Dict

logger = logging.getLogger(__name__)


class StreamService:
    """Formats and delivers Server-Sent Events."""

    def format_sse_message(self, data: str, event_type: str = 'message') -> str:
        """
        Format data as SSE message.

        Args:
            data: Message data (will be JSON-encoded if dict)
            event_type: SSE event type ('message', 'done', 'error')

        Returns:
            Formatted SSE message string
        """
        # JSON encode data if it's a dict
        if isinstance(data, dict):
            data = json.dumps(data)

        return f"event: {event_type}\ndata: {data}\n\n"

    def stream_generator(self, bedrock_stream: Iterator[str]) -> Iterator[str]:
        """
        Wrap Bedrock stream in SSE format.

        Args:
            bedrock_stream: Iterator yielding text chunks from Bedrock

        Yields:
            SSE-formatted message chunks
        """
        try:
            for chunk in bedrock_stream:
                # Format each chunk as SSE message
                yield self.format_sse_message({'chunk': chunk}, event_type='message')

            # Send completion event
            yield self.format_sse_message({'status': 'complete'}, event_type='done')

        except Exception as e:
            logger.error(f"Error in stream_generator: {e}")
            yield self.error_message(e)

    def error_message(self, error: Exception) -> str:
        """
        Format error as SSE message.

        Args:
            error: Exception instance

        Returns:
            SSE-formatted error message
        """
        error_data = {
            'error': str(error),
            'type': type(error).__name__
        }
        return self.format_sse_message(error_data, event_type='error')
