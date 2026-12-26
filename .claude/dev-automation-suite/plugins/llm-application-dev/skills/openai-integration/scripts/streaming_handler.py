"""
Server-Sent Events (SSE) Streaming Handler for Flask
Handles OpenAI streaming responses with proper error handling and connection management
"""

import json
import asyncio
import logging
from typing import AsyncGenerator, Dict, Any, Optional
from flask import Response, stream_with_context

logger = logging.getLogger(__name__)


class StreamingHandler:
    """Handle SSE streaming for OpenAI responses in Flask."""
    
    @staticmethod
    def format_sse(data: Dict[str, Any], event: Optional[str] = None) -> str:
        """
        Format data as Server-Sent Event.
        
        Args:
            data: Data to send
            event: Optional event type
            
        Returns:
            Formatted SSE string
        """
        message = f"data: {json.dumps(data)}\n\n"
        if event:
            message = f"event: {event}\n{message}"
        return message
    
    @staticmethod
    def create_sse_response(generator) -> Response:
        """
        Create a Flask Response object for SSE streaming.
        
        Args:
            generator: Generator yielding SSE formatted strings
            
        Returns:
            Flask Response configured for SSE
        """
        return Response(
            stream_with_context(generator),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',
                'Connection': 'keep-alive'
            }
        )
    
    @staticmethod
    async def stream_openai_chat(
        client,
        messages: list,
        model: str = "gpt-4o-mini",
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream OpenAI chat completion as SSE.
        
        Args:
            client: OpenAIClientWrapper instance
            messages: Chat messages
            model: Model to use
            **kwargs: Additional OpenAI parameters
            
        Yields:
            SSE formatted strings
        """
        try:
            # Send start event
            yield StreamingHandler.format_sse(
                {"type": "start", "model": model},
                event="stream_start"
            )
            
            # Stream chunks
            accumulated_content = ""
            async for chunk in client.stream_chat(messages, model=model, **kwargs):
                content = chunk.get("content", "")
                finish_reason = chunk.get("finish_reason")
                
                if content:
                    accumulated_content += content
                    yield StreamingHandler.format_sse({
                        "type": "chunk",
                        "content": content
                    })
                
                if finish_reason:
                    # Send completion event
                    yield StreamingHandler.format_sse({
                        "type": "complete",
                        "finish_reason": finish_reason,
                        "full_content": accumulated_content
                    }, event="stream_complete")
            
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield StreamingHandler.format_sse({
                "type": "error",
                "error": str(e)
            }, event="stream_error")
    
    @staticmethod
    async def stream_with_function_calls(
        client,
        messages: list,
        functions: list,
        function_map: dict,
        model: str = "gpt-4o-mini",
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat with function calling support.
        
        Args:
            client: OpenAIClientWrapper instance
            messages: Chat messages
            functions: Function definitions
            function_map: Map of function names to callables
            model: Model to use
            **kwargs: Additional parameters
            
        Yields:
            SSE formatted strings including function call events
        """
        try:
            yield StreamingHandler.format_sse(
                {"type": "start", "model": model},
                event="stream_start"
            )
            
            # Make initial request (non-streaming for function calls)
            response = await client.chat_with_functions(
                messages=messages,
                functions=functions,
                model=model,
                auto_execute=False,
                **kwargs
            )
            
            # Check for function call
            if "function_call" in response:
                function_name = response["function_call"]["name"]
                function_args = response["function_call"]["arguments"]
                
                # Send function call event
                yield StreamingHandler.format_sse({
                    "type": "function_call",
                    "name": function_name,
                    "arguments": function_args
                }, event="function_call")
                
                # Execute function
                if function_name in function_map:
                    try:
                        result = await function_map[function_name](**function_args)
                        
                        # Send function result
                        yield StreamingHandler.format_sse({
                            "type": "function_result",
                            "name": function_name,
                            "result": result
                        }, event="function_result")
                        
                        # Add function call and result to messages
                        messages.append({
                            "role": "assistant",
                            "content": None,
                            "function_call": {
                                "name": function_name,
                                "arguments": json.dumps(function_args)
                            }
                        })
                        messages.append({
                            "role": "function",
                            "name": function_name,
                            "content": json.dumps(result)
                        })
                        
                        # Get final response (streaming)
                        async for chunk in client.stream_chat(messages, model=model):
                            content = chunk.get("content", "")
                            finish_reason = chunk.get("finish_reason")
                            
                            if content:
                                yield StreamingHandler.format_sse({
                                    "type": "chunk",
                                    "content": content
                                })
                            
                            if finish_reason:
                                yield StreamingHandler.format_sse({
                                    "type": "complete",
                                    "finish_reason": finish_reason
                                }, event="stream_complete")
                        
                    except Exception as e:
                        logger.error(f"Function execution error: {e}")
                        yield StreamingHandler.format_sse({
                            "type": "error",
                            "error": f"Function execution failed: {str(e)}"
                        }, event="stream_error")
                else:
                    yield StreamingHandler.format_sse({
                        "type": "error",
                        "error": f"Function {function_name} not found"
                    }, event="stream_error")
            else:
                # No function call, just return content
                if response.get("content"):
                    yield StreamingHandler.format_sse({
                        "type": "chunk",
                        "content": response["content"]
                    })
                    yield StreamingHandler.format_sse({
                        "type": "complete",
                        "finish_reason": response.get("finish_reason", "stop")
                    }, event="stream_complete")
        
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield StreamingHandler.format_sse({
                "type": "error",
                "error": str(e)
            }, event="stream_error")


# Flask route examples
def create_streaming_routes(app, openai_client):
    """
    Create Flask routes for streaming endpoints.
    
    Args:
        app: Flask app or blueprint
        openai_client: OpenAIClientWrapper instance
    """
    from flask import request, jsonify
    
    @app.route('/api/chat/stream', methods=['POST'])
    def stream_chat():
        """Stream chat completion endpoint."""
        try:
            data = request.get_json()
            messages = data.get('messages', [])
            model = data.get('model', 'gpt-4o-mini')
            
            if not messages:
                return jsonify({"error": "Messages required"}), 400
            
            async def generate():
                async for event in StreamingHandler.stream_openai_chat(
                    openai_client, messages, model
                ):
                    yield event
            
            # Convert async generator to sync for Flask
            def sync_generator():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    gen = generate()
                    while True:
                        try:
                            yield loop.run_until_complete(gen.__anext__())
                        except StopAsyncIteration:
                            break
                finally:
                    loop.close()
            
            return StreamingHandler.create_sse_response(sync_generator())
        
        except Exception as e:
            logger.error(f"Stream endpoint error: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/chat/stream-with-functions', methods=['POST'])
    def stream_with_functions():
        """Stream chat with function calling."""
        try:
            data = request.get_json()
            messages = data.get('messages', [])
            functions = data.get('functions', [])
            function_map = data.get('function_map', {})
            model = data.get('model', 'gpt-4o-mini')
            
            async def generate():
                async for event in StreamingHandler.stream_with_function_calls(
                    openai_client, messages, functions, function_map, model
                ):
                    yield event
            
            def sync_generator():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    gen = generate()
                    while True:
                        try:
                            yield loop.run_until_complete(gen.__anext__())
                        except StopAsyncIteration:
                            break
                finally:
                    loop.close()
            
            return StreamingHandler.create_sse_response(sync_generator())
        
        except Exception as e:
            logger.error(f"Stream with functions error: {e}")
            return jsonify({"error": str(e)}), 500


# Example standalone usage
if __name__ == "__main__":
    import sys
    sys.path.append('..')
    from openai_client import OpenAIClientWrapper
    
    async def example():
        client = OpenAIClientWrapper()
        
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Write a short poem about Python."}
        ]
        
        print("Streaming response:")
        async for event in StreamingHandler.stream_openai_chat(client, messages):
            print(event)
    
    asyncio.run(example())
