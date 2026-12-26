# OpenAI API Patterns: Chat Completions vs Responses API

## Overview

This guide covers the differences between OpenAI's Chat Completions API (legacy) and the new Responses API, including migration patterns and best practices.

## Quick Comparison

| Feature | Chat Completions | Responses API |
|---------|-----------------|---------------|
| **Endpoint** | `/v1/chat/completions` | `/v1/responses` |
| **State Management** | Manual | Built-in with `store: true` |
| **Built-in Tools** | Custom only | Web search, file search, code interpreter, MCP |
| **Function Calling** | External tagging | Internal tagging |
| **Reasoning Models** | Basic support | Enhanced with reasoning items |
| **Cache Utilization** | Lower | 40-80% better |
| **Multi-turn Context** | Manual message management | `previous_response_id` |

## Chat Completions API

### Basic Request

```python
from openai import OpenAI
client = OpenAI()

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello!"}
    ],
    temperature=0.7,
    max_tokens=150
)

content = response.choices[0].message.content
```

### Streaming

```python
stream = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages,
    stream=True
)

for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")
```

### Function Calling (External Tagging)

```python
functions = [{
    "type": "function",  # External tag
    "function": {
        "name": "get_weather",
        "description": "Get weather for a location",
        "strict": True,  # Explicit strict mode
        "parameters": {
            "type": "object",
            "properties": {
                "location": {"type": "string"}
            },
            "required": ["location"]
        }
    }
}]

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages,
    functions=functions
)
```

### Multi-turn Conversations

```python
# Manual context management
messages = [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "What is Python?"}
]

response1 = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages
)

# Append assistant response
messages.append(response1.choices[0].message)

# Add next user message
messages.append({"role": "user", "content": "What's it used for?"})

response2 = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages
)
```

## Responses API

### Basic Request

```python
from openai import OpenAI
client = OpenAI()

response = client.responses.create(
    model="gpt-4o-mini",
    instructions="You are a helpful assistant.",  # Separated from input
    input="Hello!",
    store=True  # Enable state management
)

content = response.output_text  # Helper method
```

### Using Items (Flexible Input)

```python
# Can pass messages array
response = client.responses.create(
    model="gpt-4o-mini",
    input=[
        {"role": "user", "content": "Hello!"}
    ]
)

# Or simple string
response = client.responses.create(
    model="gpt-4o-mini",
    input="Hello!"
)
```

### Function Calling (Internal Tagging)

```python
# Internal tagging - simpler structure
functions = [{
    "type": "function",
    "name": "get_weather",  # No nested "function" object
    "description": "Get weather for a location",
    # Strict mode is default, no need to specify
    "parameters": {
        "type": "object",
        "properties": {
            "location": {"type": "string"}
        },
        "required": ["location"]
    }
}]

response = client.responses.create(
    model="gpt-4o-mini",
    input="What's the weather in SF?",
    functions=functions
)
```

### Multi-turn with State

```python
# First turn
response1 = client.responses.create(
    model="gpt-4o-mini",
    input="What is Python?",
    store=True  # Store context
)

# Second turn - automatic context
response2 = client.responses.create(
    model="gpt-4o-mini",
    input="What's it used for?",
    previous_response_id=response1.id,  # Link to previous
    store=True
)
```

### Stateless with Encrypted Reasoning

```python
# For ZDR organizations
response = client.responses.create(
    model="gpt-4o-mini",
    input=prompt,
    store=False,  # No persistence
    include=["reasoning.encrypted_content"]  # Get encrypted reasoning
)

# Use encrypted reasoning in next request
next_response = client.responses.create(
    model="gpt-4o-mini",
    input=next_prompt,
    input=[previous_response.output],  # Pass encrypted reasoning
    store=False
)
```

### Built-in Tools

```python
# Web search
response = client.responses.create(
    model="gpt-4o-mini",
    input="What are the latest AI developments?",
    tools=[{"type": "web_search"}]
)

# File search
response = client.responses.create(
    model="gpt-4o-mini",
    input="Summarize this document",
    tools=[{"type": "file_search"}],
    files=[file_id]
)

# Code interpreter
response = client.responses.create(
    model="gpt-4o-mini",
    input="Analyze this data",
    tools=[{"type": "code_interpreter"}]
)
```

## Migration Guide

### Step 1: Update Endpoint

```python
# Before
response = client.chat.completions.create(...)

# After
response = client.responses.create(...)
```

### Step 2: Separate Instructions and Input

```python
# Before
messages=[
    {"role": "system", "content": "You are helpful."},
    {"role": "user", "content": "Hello!"}
]

# After
instructions="You are helpful."
input="Hello!"
```

### Step 3: Update Function Definitions

```python
# Before (external tagging)
{
    "type": "function",
    "function": {
        "name": "get_weather",
        "strict": True,
        "parameters": {...}
    }
}

# After (internal tagging, strict by default)
{
    "type": "function",
    "name": "get_weather",
    "parameters": {...}
}
```

### Step 4: Handle Response Structure

```python
# Before
content = response.choices[0].message.content

# After
content = response.output_text  # or response.output[0].content
```

### Step 5: Update Structured Outputs

```python
# Before
response_format={
    "type": "json_schema",
    "json_schema": {
        "name": "person",
        "strict": True,
        "schema": {...}
    }
}

# After  
text={
    "format": {
        "type": "json_schema",
        "name": "person",
        "strict": True,
        "schema": {...}
    }
}
```

## Best Practices

### When to Use Chat Completions

- Existing integrations that work well
- Need for explicit control over context
- Testing against established benchmarks
- Gradual migration timeline

### When to Use Responses API

- New projects (recommended)
- Need for built-in tools (web search, etc.)
- Want better caching and performance
- Reasoning models (o1-preview, o1-mini)
- Multi-turn conversations with state

### Hybrid Approach

```python
class OpenAIClient:
    """Support both APIs during migration."""
    
    def __init__(self):
        self.client = OpenAI()
        self.use_responses_api = os.getenv("USE_RESPONSES_API", "true").lower() == "true"
    
    async def complete(self, messages, **kwargs):
        if self.use_responses_api:
            return await self._responses_complete(messages, **kwargs)
        else:
            return await self._chat_complete(messages, **kwargs)
```

## Performance Differences

### Cache Hit Rates

**Chat Completions:** ~20-40% cache hits  
**Responses API:** ~60-80% cache hits

**Cost Impact:** 50% cache discount on input tokens

### Reasoning Quality (SWE-bench)

**Chat Completions:** Baseline  
**Responses API:** +3% improvement with same prompt

## Model Availability

### Chat Completions & Responses
- GPT-4o, GPT-4o-mini
- GPT-4, GPT-4-turbo
- GPT-3.5-turbo

### Responses Only
- o1-preview, o1-mini (reasoning models)

## Error Handling

### Common Error Types

```python
from openai import (
    APIError,
    APIConnectionError,
    RateLimitError,
    APIStatusError
)

try:
    response = client.responses.create(...)
except RateLimitError:
    # Handle rate limiting
    pass
except APIConnectionError:
    # Handle connection issues
    pass
except APIStatusError as e:
    # Handle status errors
    print(f"Status {e.status_code}: {e.message}")
except APIError as e:
    # General API error
    print(f"API error: {e}")
```

## Code Examples Repository

### Flask Chat Completions

```python
@app.route('/api/chat', methods=['POST'])
async def chat():
    data = request.json
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=data['messages']
    )
    return jsonify({
        "content": response.choices[0].message.content,
        "usage": dict(response.usage)
    })
```

### Flask Responses API

```python
@app.route('/api/chat', methods=['POST'])
async def chat():
    data = request.json
    response = await client.responses.create(
        model="gpt-4o-mini",
        input=data['input'],
        instructions=data.get('instructions'),
        store=True
    )
    return jsonify({
        "content": response.output_text,
        "response_id": response.id
    })
```

## Summary

**For new projects:** Use Responses API for better performance and built-in tools.  
**For existing projects:** Evaluate migration based on feature needs and timeline.  
**For maximum compatibility:** Support both APIs with feature flags during transition.
