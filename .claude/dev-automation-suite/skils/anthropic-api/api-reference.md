# Claude API Reference

## Core Endpoints

### Messages API

**POST** `https://api.anthropic.com/v1/messages`

Primary endpoint for chat completions with streaming support.

#### Request Headers
```python
{
    "x-api-key": "YOUR_API_KEY",
    "anthropic-version": "2023-06-01",  # Required
    "content-type": "application/json"
}
```

#### Request Body
```python
{
    "model": "claude-sonnet-4-20250514",  # Latest production model
    "max_tokens": 4096,                   # Required, max output tokens
    "messages": [                          # Required, conversation history
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi there!"},
        {"role": "user", "content": "How are you?"}
    ],
    "system": "You are a helpful assistant",  # Optional system prompt
    "temperature": 1.0,                    # Optional, 0.0-1.0
    "stream": False,                       # Enable SSE streaming
    "tools": []                            # Optional, for function calling
}
```

#### Models
- `claude-sonnet-4-20250514` - Most capable, balanced performance (recommended)
- `claude-opus-4-20250514` - Highest intelligence, slower/costier
- `claude-haiku-4-20250514` - Fastest, most cost-effective

## Streaming

Enable with `"stream": True` in request body. Returns Server-Sent Events (SSE).

### Event Types
```
event: message_start      # Initial metadata
event: content_block_start
event: content_block_delta # Incremental text chunks
event: content_block_stop
event: message_delta      # Usage metadata updates
event: message_stop       # Stream complete
```

### Example Stream Event
```json
event: content_block_delta
data: {
  "type": "content_block_delta",
  "index": 0,
  "delta": {
    "type": "text_delta",
    "text": "Hello"
  }
}
```

## Tool Use (Function Calling)

### Request Format
```python
{
    "model": "claude-sonnet-4-20250514",
    "max_tokens": 4096,
    "tools": [
        {
            "name": "search_files",
            "description": "Search through uploaded files",
            "input_schema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "file_ids": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["query"]
            }
        }
    ],
    "messages": [{"role": "user", "content": "Find documents about sales"}]
}
```

### Tool Use Response
```json
{
  "id": "msg_123",
  "content": [
    {
      "type": "tool_use",
      "id": "toolu_456",
      "name": "search_files",
      "input": {"query": "sales documents"}
    }
  ],
  "stop_reason": "tool_use"
}
```

### Providing Tool Results
```python
{
    "messages": [
        {"role": "user", "content": "Find sales docs"},
        {
            "role": "assistant",
            "content": [
                {
                    "type": "tool_use",
                    "id": "toolu_456",
                    "name": "search_files",
                    "input": {"query": "sales documents"}
                }
            ]
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "toolu_456",
                    "content": "Found 3 documents: ..."
                }
            ]
        }
    ]
}
```

## Prompt Caching

Reduce costs for repeated content by enabling prompt caching.

### Cache Breakpoints
Mark content with cache control to enable caching:

```python
{
    "model": "claude-sonnet-4-20250514",
    "max_tokens": 1024,
    "system": [
        {
            "type": "text",
            "text": "Large system prompt or knowledge base...",
            "cache_control": {"type": "ephemeral"}  # Cache this content
        }
    ],
    "messages": [{"role": "user", "content": "Question about cached content"}]
}
```

### Best Practices
- Cache content that appears in multiple requests
- Minimum 1024 tokens recommended for cost effectiveness
- Caches last 5 minutes of inactivity
- Place cache breakpoints at end of large content blocks
- Use for: system prompts, knowledge bases, conversation history

### Pricing Impact
- Cache writes: 25% more than base input tokens
- Cache reads: 90% cheaper than base input tokens
- ROI after 2-3 cache hits

## Rate Limits

### Default Limits
- Requests per minute: 50
- Tokens per minute: 40,000
- Tokens per day: 1,000,000

### Headers for Monitoring
Response includes rate limit headers:
```
anthropic-ratelimit-requests-limit: 50
anthropic-ratelimit-requests-remaining: 49
anthropic-ratelimit-requests-reset: 2024-01-01T00:01:00Z
anthropic-ratelimit-tokens-limit: 40000
anthropic-ratelimit-tokens-remaining: 39500
anthropic-ratelimit-tokens-reset: 2024-01-01T00:01:00Z
```

## Error Handling

### Common Status Codes
- `400` - Invalid request (check parameters)
- `401` - Invalid API key
- `403` - Permission denied
- `429` - Rate limit exceeded
- `500` - Server error (retry with backoff)
- `529` - Overloaded (retry with exponential backoff)

### Error Response Format
```json
{
  "type": "error",
  "error": {
    "type": "rate_limit_error",
    "message": "Rate limit exceeded"
  }
}
```

## Token Counting

Approximate token estimation:
- 1 token ≈ 4 characters
- 1 token ≈ 0.75 words

For precise counting, use the tokenizer API or count server-side from response usage metadata.
