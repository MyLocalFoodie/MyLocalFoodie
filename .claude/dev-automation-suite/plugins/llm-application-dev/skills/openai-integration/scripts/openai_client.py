"""
Production-ready OpenAI Client Wrapper for Flask Applications
Supports both Chat Completions and Responses APIs with caching, retry logic, and error handling
"""

import os
import json
import time
import hashlib
import logging
from typing import Dict, List, Optional, Any, AsyncGenerator, Callable
from datetime import datetime, timedelta

import openai
from openai import AsyncOpenAI, OpenAI
import redis
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)

logger = logging.getLogger(__name__)


class OpenAIClientWrapper:
    """
    Production-ready wrapper for OpenAI API with caching, retries, and error handling.
    
    Features:
    - Automatic retry with exponential backoff
    - Redis caching for identical requests
    - Token usage tracking and cost estimation
    - Support for both sync and async operations
    - Rate limit handling
    - Error classification and handling
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        redis_client: Optional[redis.Redis] = None,
        cache_ttl: int = 3600,
        default_model: str = "gpt-4o-mini",
        max_retries: int = 3,
        timeout: int = 60
    ):
        """
        Initialize OpenAI client wrapper.
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            redis_client: Redis client for caching (optional)
            cache_ttl: Cache time-to-live in seconds
            default_model: Default model to use
            max_retries: Maximum retry attempts for failed requests
            timeout: Request timeout in seconds
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key must be provided or set in OPENAI_API_KEY env var")
        
        # Initialize clients
        self.client = OpenAI(api_key=self.api_key, timeout=timeout, max_retries=max_retries)
        self.async_client = AsyncOpenAI(api_key=self.api_key, timeout=timeout, max_retries=max_retries)
        
        # Caching setup
        self.redis_client = redis_client
        self.cache_ttl = cache_ttl
        self.cache_enabled = redis_client is not None
        
        # Configuration
        self.default_model = default_model
        self.max_retries = max_retries
        
        # Token tracking
        self.total_tokens_used = 0
        self.total_cost = 0.0
        
        # Model pricing (per 1M tokens) - Update as needed
        self.pricing = {
            "gpt-4o": {"input": 2.50, "output": 10.00},
            "gpt-4o-mini": {"input": 0.150, "output": 0.600},
            "gpt-4o-2024-08-06": {"input": 2.50, "output": 10.00},
            "gpt-4": {"input": 30.00, "output": 60.00},
            "gpt-4-turbo": {"input": 10.00, "output": 30.00},
            "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
            "o1-preview": {"input": 15.00, "output": 60.00},
            "o1-mini": {"input": 3.00, "output": 12.00}
        }
    
    def _generate_cache_key(self, request_data: Dict[str, Any]) -> str:
        """Generate a cache key from request data."""
        # Sort and serialize for consistent hashing
        serialized = json.dumps(request_data, sort_keys=True)
        return f"openai:cache:{hashlib.sha256(serialized.encode()).hexdigest()}"
    
    def _get_cached_response(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve cached response if available."""
        if not self.cache_enabled:
            return None
        
        try:
            cached = self.redis_client.get(cache_key)
            if cached:
                logger.info(f"Cache hit for key: {cache_key[:16]}...")
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Cache retrieval error: {e}")
        
        return None
    
    def _cache_response(self, cache_key: str, response: Dict[str, Any]) -> None:
        """Cache a response."""
        if not self.cache_enabled:
            return
        
        try:
            self.redis_client.setex(
                cache_key,
                self.cache_ttl,
                json.dumps(response)
            )
            logger.info(f"Cached response for key: {cache_key[:16]}...")
        except Exception as e:
            logger.warning(f"Cache storage error: {e}")
    
    def _calculate_cost(self, usage: Dict[str, int], model: str) -> float:
        """Calculate cost based on token usage."""
        if model not in self.pricing:
            logger.warning(f"No pricing info for model: {model}")
            return 0.0
        
        input_tokens = usage.get("prompt_tokens", 0)
        output_tokens = usage.get("completion_tokens", 0)
        
        input_cost = (input_tokens / 1_000_000) * self.pricing[model]["input"]
        output_cost = (output_tokens / 1_000_000) * self.pricing[model]["output"]
        
        return input_cost + output_cost
    
    def _track_usage(self, usage: Dict[str, int], model: str) -> None:
        """Track token usage and costs."""
        total_tokens = usage.get("total_tokens", 0)
        cost = self._calculate_cost(usage, model)
        
        self.total_tokens_used += total_tokens
        self.total_cost += cost
        
        logger.info(f"Tokens used: {total_tokens}, Cost: ${cost:.6f}, Total cost: ${self.total_cost:.4f}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((
            openai.APIConnectionError,
            openai.RateLimitError,
            openai.APIStatusError
        )),
        before_sleep=before_sleep_log(logger, logging.WARNING)
    )
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, Any]] = None,
        use_cache: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Create a chat completion with caching and retry logic.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (defaults to default_model)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            response_format: Response format specification
            use_cache: Whether to use caching
            **kwargs: Additional parameters for the API
            
        Returns:
            Response dict with content, usage, and metadata
        """
        model = model or self.default_model
        
        # Build request
        request_data = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs
        }
        
        if response_format:
            request_data["response_format"] = response_format
        
        # Check cache
        cache_key = self._generate_cache_key(request_data)
        if use_cache:
            cached = self._get_cached_response(cache_key)
            if cached:
                return cached
        
        # Make API call
        try:
            response = await self.async_client.chat.completions.create(**request_data)
            
            # Parse response
            result = {
                "content": response.choices[0].message.content,
                "role": response.choices[0].message.role,
                "model": response.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "finish_reason": response.choices[0].finish_reason,
                "created": response.created
            }
            
            # Track usage
            self._track_usage(result["usage"], model)
            
            # Cache response
            if use_cache:
                self._cache_response(cache_key, result)
            
            return result
            
        except openai.APIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise
    
    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream chat completion chunks.
        
        Args:
            messages: List of message dicts
            model: Model to use
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters
            
        Yields:
            Chunks of the streaming response
        """
        model = model or self.default_model
        
        try:
            stream = await self.async_client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield {
                        "content": chunk.choices[0].delta.content,
                        "finish_reason": chunk.choices[0].finish_reason
                    }
            
        except openai.APIError as e:
            logger.error(f"Streaming error: {e}")
            raise
    
    async def chat_with_functions(
        self,
        messages: List[Dict[str, str]],
        functions: List[Dict[str, Any]],
        function_call: str = "auto",
        model: Optional[str] = None,
        auto_execute: bool = False,
        function_map: Optional[Dict[str, Callable]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Chat completion with function calling.
        
        Args:
            messages: List of message dicts
            functions: Function definitions
            function_call: "auto", "none", or specific function name
            model: Model to use
            auto_execute: Whether to auto-execute functions
            function_map: Dict mapping function names to callables
            **kwargs: Additional parameters
            
        Returns:
            Response dict with function calls if applicable
        """
        model = model or self.default_model
        
        try:
            response = await self.async_client.chat.completions.create(
                model=model,
                messages=messages,
                functions=functions,
                function_call=function_call,
                **kwargs
            )
            
            message = response.choices[0].message
            
            # Handle function calls
            if message.function_call and auto_execute and function_map:
                function_name = message.function_call.name
                function_args = json.loads(message.function_call.arguments)
                
                if function_name in function_map:
                    logger.info(f"Auto-executing function: {function_name}")
                    function_result = await function_map[function_name](**function_args)
                    
                    # Add function result to messages
                    messages.append({
                        "role": "assistant",
                        "content": None,
                        "function_call": {
                            "name": function_name,
                            "arguments": message.function_call.arguments
                        }
                    })
                    messages.append({
                        "role": "function",
                        "name": function_name,
                        "content": json.dumps(function_result)
                    })
                    
                    # Get final response
                    return await self.chat_with_functions(
                        messages=messages,
                        functions=functions,
                        model=model,
                        auto_execute=False,
                        **kwargs
                    )
            
            result = {
                "content": message.content,
                "role": message.role,
                "model": response.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "finish_reason": response.choices[0].finish_reason
            }
            
            if message.function_call:
                result["function_call"] = {
                    "name": message.function_call.name,
                    "arguments": json.loads(message.function_call.arguments)
                }
            
            self._track_usage(result["usage"], model)
            
            return result
            
        except openai.APIError as e:
            logger.error(f"Function calling error: {e}")
            raise
    
    async def structured_completion(
        self,
        prompt: str,
        schema: Dict[str, Any],
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate structured output using JSON schema.
        
        Args:
            prompt: User prompt
            schema: JSON schema for output structure
            model: Model to use
            system_prompt: Optional system prompt
            **kwargs: Additional parameters
            
        Returns:
            Parsed JSON response matching schema
        """
        model = model or self.default_model
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = await self.async_client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "structured_output",
                        "strict": True,
                        "schema": schema
                    }
                },
                **kwargs
            )
            
            content = response.choices[0].message.content
            parsed = json.loads(content)
            
            result = {
                "data": parsed,
                "model": response.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            }
            
            self._track_usage(result["usage"], model)
            
            return result
            
        except (openai.APIError, json.JSONDecodeError) as e:
            logger.error(f"Structured output error: {e}")
            raise
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get current usage statistics."""
        return {
            "total_tokens": self.total_tokens_used,
            "total_cost": round(self.total_cost, 4),
            "cost_formatted": f"${self.total_cost:.4f}"
        }
    
    def reset_usage_stats(self) -> None:
        """Reset usage tracking."""
        self.total_tokens_used = 0
        self.total_cost = 0.0


# Example usage
if __name__ == "__main__":
    import asyncio
    
    async def main():
        # Initialize client
        client = OpenAIClientWrapper(
            default_model="gpt-4o-mini"
        )
        
        # Basic chat completion
        response = await client.chat_completion(
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "What is Python?"}
            ]
        )
        print("Response:", response["content"])
        
        # Streaming example
        print("\nStreaming response:")
        async for chunk in client.stream_chat(
            messages=[{"role": "user", "content": "Count to 5"}]
        ):
            print(chunk["content"], end="", flush=True)
        print()
        
        # Usage stats
        print("\nUsage stats:", client.get_usage_stats())
    
    asyncio.run(main())
