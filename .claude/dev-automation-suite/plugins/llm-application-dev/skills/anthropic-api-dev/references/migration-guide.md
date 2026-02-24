# OpenAI to Claude Migration Guide

## Overview

This guide covers migrating from OpenAI's API to Claude's API, including differences in authentication, request format, streaming, function calling, and best practices.

## Key Differences Summary

| Feature | OpenAI | Claude |
|---------|--------|--------|
| **Authentication** | `Authorization: Bearer sk-...` | `x-api-key: sk-ant-...` + version header |
| **Endpoint** | `/v1/chat/completions` | `/v1/messages` |
| **Model names** | `gpt-4`, `gpt-3.5-turbo` | `claude-sonnet-4-20250514` |
| **Max tokens** | Optional | **Required** |
| **System prompt** | In messages array | Separate `system` parameter |
| **Function calling** | `functions` + `function_call` | `tools` (always available) |
| **Streaming events** | `data: [DONE]` | Structured event types |

## Authentication

### OpenAI
```python
import openai

openai.api_key = "sk-..."

response = openai.ChatCompletion.create(...)
```

### Claude
```python
import anthropic

client = anthropic.Anthropic(api_key="sk-ant-...")

response = client.messages.create(...)
```

### Headers Comparison

**OpenAI:**
```python
headers = {
    "Authorization": "Bearer sk-...",
    "Content-Type": "application/json"
}
```

**Claude:**
```python
headers = {
    "x-api-key": "sk-ant-...",
    "anthropic-version": "2023-06-01",  # Required
    "content-type": "application/json"
}
```

## Request Format

### OpenAI Request
```python
response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello!"},
        {"role": "assistant", "content": "Hi there!"},
        {"role": "user", "content": "How are you?"}
    ],
    temperature=0.7,
    max_tokens=150  # Optional
)
```

### Claude Request
```python
response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,  # REQUIRED
    system="You are a helpful assistant.",  # Separate from messages
    messages=[
        {"role": "user", "content": "Hello!"},
        {"role": "assistant", "content": "Hi there!"},
        {"role": "user", "content": "How are you?"}
    ],
    temperature=1.0
)
```

### Key Changes

1. **System prompt**: Move from messages array to `system` parameter
2. **Max tokens**: Now required (not optional)
3. **Messages**: Only user/assistant roles (no system)
4. **Model names**: Use Claude-specific model identifiers

## Migration Helper Function

```python
def convert_openai_to_claude(openai_request):
    """Convert OpenAI request format to Claude format."""
    
    # Extract system message
    messages = openai_request.get("messages", [])
    system_content = None
    claude_messages = []
    
    for msg in messages:
        if msg["role"] == "system":
            system_content = msg["content"]
        else:
            claude_messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
    
    # Build Claude request
    claude_request = {
        "model": map_model(openai_request.get("model")),
        "max_tokens": openai_request.get("max_tokens", 4096),
        "messages": claude_messages
    }
    
    # Add optional parameters
    if system_content:
        claude_request["system"] = system_content
    
    if "temperature" in openai_request:
        claude_request["temperature"] = openai_request["temperature"]
    
    if "stream" in openai_request:
        claude_request["stream"] = openai_request["stream"]
    
    return claude_request

def map_model(openai_model):
    """Map OpenAI model to Claude equivalent."""
    mapping = {
        "gpt-4": "claude-opus-4-20250514",
        "gpt-4-turbo": "claude-sonnet-4-20250514",
        "gpt-3.5-turbo": "claude-sonnet-4-20250514"
    }
    return mapping.get(openai_model, "claude-sonnet-4-20250514")
```

## Response Format

### OpenAI Response
```python
{
  "id": "chatcmpl-123",
  "object": "chat.completion",
  "created": 1677652288,
  "model": "gpt-4",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "Hello! How can I help you today?"
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 9,
    "completion_tokens": 12,
    "total_tokens": 21
  }
}

# Access: response.choices[0].message.content
```

### Claude Response
```python
{
  "id": "msg_123",
  "type": "message",
  "role": "assistant",
  "content": [
    {
      "type": "text",
      "text": "Hello! How can I help you today?"
    }
  ],
  "model": "claude-sonnet-4-20250514",
  "stop_reason": "end_turn",
  "usage": {
    "input_tokens": 9,
    "output_tokens": 12
  }
}

# Access: response.content[0].text
```

### Response Adapter

```python
def adapt_claude_response_to_openai(claude_response):
    """Adapt Claude response to OpenAI format for compatibility."""
    return {
        "id": claude_response.id,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": claude_response.model,
        "choices": [{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": claude_response.content[0].text
            },
            "finish_reason": map_stop_reason(claude_response.stop_reason)
        }],
        "usage": {
            "prompt_tokens": claude_response.usage.input_tokens,
            "completion_tokens": claude_response.usage.output_tokens,
            "total_tokens": claude_response.usage.input_tokens + claude_response.usage.output_tokens
        }
    }

def map_stop_reason(claude_reason):
    """Map Claude stop reasons to OpenAI equivalents."""
    mapping = {
        "end_turn": "stop",
        "max_tokens": "length",
        "stop_sequence": "stop",
        "tool_use": "function_call"
    }
    return mapping.get(claude_reason, "stop")
```

## Streaming Migration

### OpenAI Streaming
```python
response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Tell me a story"}],
    stream=True
)

for chunk in response:
    if chunk.choices[0].delta.get("content"):
        print(chunk.choices[0].delta.content, end="", flush=True)
```

### Claude Streaming
```python
with client.messages.stream(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    messages=[{"role": "user", "content": "Tell me a story"}]
) as stream:
    for event in stream:
        if event.type == "content_block_delta":
            print(event.delta.text, end="", flush=True)
```

### Unified Streaming Adapter

```python
def stream_response(messages, use_claude=True):
    """Unified streaming interface for both APIs."""
    if use_claude:
        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=messages
        ) as stream:
            for event in stream:
                if event.type == "content_block_delta":
                    yield event.delta.text
    else:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=messages,
            stream=True
        )
        for chunk in response:
            if chunk.choices[0].delta.get("content"):
                yield chunk.choices[0].delta.content
```

## Function Calling Migration

### OpenAI Function Calling
```python
functions = [
    {
        "name": "get_weather",
        "description": "Get current weather",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {"type": "string"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}
            },
            "required": ["location"]
        }
    }
]

response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "What's the weather in Boston?"}],
    functions=functions,
    function_call="auto"
)

# Check for function call
if response.choices[0].message.get("function_call"):
    function_name = response.choices[0].message.function_call.name
    arguments = json.loads(response.choices[0].message.function_call.arguments)
```

### Claude Tool Use
```python
tools = [
    {
        "name": "get_weather",
        "description": "Get current weather",
        "input_schema": {  # Note: input_schema not parameters
            "type": "object",
            "properties": {
                "location": {"type": "string"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}
            },
            "required": ["location"]
        }
    }
]

response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    messages=[{"role": "user", "content": "What's the weather in Boston?"}],
    tools=tools
)

# Check for tool use
if response.stop_reason == "tool_use":
    tool_use_block = next(
        block for block in response.content 
        if block.type == "tool_use"
    )
    function_name = tool_use_block.name
    arguments = tool_use_block.input
```

### Function/Tool Converter

```python
def convert_function_to_tool(openai_function):
    """Convert OpenAI function to Claude tool format."""
    return {
        "name": openai_function["name"],
        "description": openai_function["description"],
        "input_schema": openai_function["parameters"]  # Rename parameters to input_schema
    }

def convert_tool_to_function(claude_tool):
    """Convert Claude tool to OpenAI function format."""
    return {
        "name": claude_tool["name"],
        "description": claude_tool["description"],
        "parameters": claude_tool["input_schema"]  # Rename input_schema to parameters
    }
```

### Tool Results

**OpenAI:**
```python
messages.append({
    "role": "function",
    "name": function_name,
    "content": json.dumps(result)
})
```

**Claude:**
```python
messages.append({
    "role": "user",
    "content": [
        {
            "type": "tool_result",
            "tool_use_id": tool_use_block.id,
            "content": json.dumps(result)
        }
    ]
})
```

## Flask Endpoint Migration

### Before (OpenAI)
```python
@app.route('/api/chat', methods=['POST'])
def chat():
    messages = request.json.get('messages')
    
    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=messages
    )
    
    return jsonify({
        "message": response.choices[0].message.content,
        "usage": response.usage
    })
```

### After (Claude)
```python
@app.route('/api/chat', methods=['POST'])
def chat():
    messages = request.json.get('messages')
    
    # Extract system message if present
    system = None
    claude_messages = []
    for msg in messages:
        if msg['role'] == 'system':
            system = msg['content']
        else:
            claude_messages.append(msg)
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=system,
        messages=claude_messages
    )
    
    return jsonify({
        "message": response.content[0].text,
        "usage": {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens
        }
    })
```

## Database Schema Updates

If storing provider-specific data, update schemas:

```python
# Before
class Message(EmbeddedDocument):
    role = fields.StringField(choices=['system', 'user', 'assistant', 'function'])
    content = fields.StringField()
    function_call = fields.DictField()  # OpenAI specific

# After  
class Message(EmbeddedDocument):
    role = fields.StringField(choices=['user', 'assistant'])  # No system
    content = fields.StringField()
    
    # Universal tool/function support
    tool_calls = fields.ListField(fields.DictField())
    tool_results = fields.ListField(fields.DictField())
```

## Cost Comparison

### Pricing (as of 2024)

**OpenAI GPT-4:**
- Input: $0.03 per 1K tokens
- Output: $0.06 per 1K tokens

**Claude Sonnet 4:**
- Input: $0.003 per 1K tokens (10x cheaper)
- Output: $0.015 per 1K tokens (4x cheaper)
- Cache read: $0.0003 per 1K tokens (100x cheaper than GPT-4)

### Cost Tracking Migration

```python
def track_cost(provider, usage):
    """Track costs across providers."""
    if provider == "openai":
        input_cost = usage["prompt_tokens"] * 0.03 / 1000
        output_cost = usage["completion_tokens"] * 0.06 / 1000
    elif provider == "claude":
        input_cost = usage["input_tokens"] * 0.003 / 1000
        output_cost = usage["output_tokens"] * 0.015 / 1000
        
        # Include cache savings
        if "cache_read_input_tokens" in usage:
            cache_savings = usage["cache_read_input_tokens"] * (0.003 - 0.0003) / 1000
            input_cost -= cache_savings
    
    return input_cost + output_cost
```

## Testing Both APIs

Dual implementation for gradual migration:

```python
class ChatClient:
    """Unified interface for both APIs."""
    
    def __init__(self, provider="claude"):
        self.provider = provider
        if provider == "claude":
            self.client = anthropic.Anthropic(api_key="...")
        else:
            self.client = openai
            openai.api_key = "..."
    
    def create_message(self, messages, **kwargs):
        """Create message using current provider."""
        if self.provider == "claude":
            return self._create_claude(messages, **kwargs)
        else:
            return self._create_openai(messages, **kwargs)
    
    def _create_claude(self, messages, **kwargs):
        # Convert and call Claude
        converted = convert_openai_to_claude({"messages": messages, **kwargs})
        response = self.client.messages.create(**converted)
        return adapt_claude_response_to_openai(response)
    
    def _create_openai(self, messages, **kwargs):
        # Call OpenAI directly
        return openai.ChatCompletion.create(messages=messages, **kwargs)
```

## Migration Checklist

- [ ] Update authentication (API keys and headers)
- [ ] Separate system prompts from messages array
- [ ] Add required `max_tokens` parameter
- [ ] Update model names to Claude equivalents
- [ ] Convert function definitions to tool format
- [ ] Update response parsing (`.content[0].text`)
- [ ] Migrate streaming event handling
- [ ] Update database schemas (remove 'system' role)
- [ ] Implement prompt caching for cost savings
- [ ] Update cost tracking calculations
- [ ] Test tool/function calling flows
- [ ] Update error handling for Claude-specific errors
- [ ] Configure rate limiting for new endpoints
- [ ] Update frontend to handle new response format
- [ ] Test conversation history management
- [ ] Deploy and monitor performance

## Rollback Plan

Keep OpenAI implementation for quick rollback:

```python
# Environment-based switching
CHAT_PROVIDER = os.getenv("CHAT_PROVIDER", "claude")

def get_chat_client():
    return ChatClient(provider=CHAT_PROVIDER)
```

Set `CHAT_PROVIDER=openai` to immediately rollback if issues arise.
