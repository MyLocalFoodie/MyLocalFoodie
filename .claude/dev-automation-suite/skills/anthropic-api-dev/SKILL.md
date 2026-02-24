---
name: anthropic-api-dev
description: Build production-ready Claude API chat features with streaming responses, multi-turn conversations, function calling (file search, vector search, knowledge bases, document editing), prompt caching, and conversation management. Use when developing or migrating chat applications to Claude API, replacing OpenAI implementations, or integrating AI chat into Flask/web applications.
license: MIT
---

# Anthropic API Dev

Production-ready Claude API integration skill for deploying AI chat features with streaming, conversation management, tool use, and prompt caching.

## Overview

This skill provides complete, tested patterns for integrating Claude API into production applications. It covers:

1. **Streaming responses** - Real-time SSE streaming for responsive chat UIs
2. **Multi-turn conversations** - Conversation history management with MongoDB/SQL
3. **Tool/function calling** - File search, vector search, knowledge bases, document editing
4. **Prompt caching** - Cost optimization strategies (90% savings on cache hits)
5. **OpenAI migration** - Drop-in replacement patterns and conversion utilities

## When to Use This Skill

Trigger this skill for:
- Implementing Claude-powered chat features
- Replacing OpenAI API with Claude API
- Debugging streaming, caching, or tool use issues
- Optimizing costs with prompt caching
- Architecting conversation management systems
- Integrating file search or knowledge base tools

## Quick Start

### 1. Basic Chat Implementation

```python
import anthropic

client = anthropic.Anthropic(api_key="YOUR_API_KEY")

response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,  # Required
    messages=[
        {"role": "user", "content": "Hello!"}
    ]
)

text = response.content[0].text
```

### 2. Streaming Implementation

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

### 3. Conversation Management

```python
# Load conversation history
messages = [
    {"role": "user", "content": "My name is Alice"},
    {"role": "assistant", "content": "Nice to meet you, Alice!"},
    {"role": "user", "content": "What's my name?"}
]

response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=1024,
    messages=messages
)
```

## Core Workflows

### Workflow 1: New Chat Feature Development

For building a complete chat feature from scratch:

1. **Set up database** - Use database-schemas/ templates (MongoDB or SQL)
2. **Implement backend** - Adapt backend-template/chat_endpoints.py
3. **Create frontend** - Customize frontend-template/chat-ui.html
4. **Test streaming** - Run scripts/test_streaming.py
5. **Optimize caching** - Review references/prompt-caching.md

### Workflow 2: OpenAI to Claude Migration

For replacing existing OpenAI implementation:

1. **Analyze current code** - Identify OpenAI API calls
2. **Convert requests** - Use scripts/migrate_openai_to_claude.py
3. **Update authentication** - Change from Bearer to x-api-key header
4. **Separate system prompts** - Move from messages to system parameter
5. **Update function calling** - Convert functions to tools format
6. **Test streaming** - Verify SSE event handling
7. **Review migration guide** - See references/migration-guide.md

### Workflow 3: Adding Tool Use

For implementing function calling:

1. **Define tools** - Create tool schemas per references/function-calling.md
2. **Implement handlers** - Write tool execution functions
3. **Handle tool use** - Check for stop_reason == "tool_use"
4. **Return results** - Provide tool_result in follow-up message
5. **Continue conversation** - Send tool results back to Claude

### Workflow 4: Cost Optimization

For reducing API costs with prompt caching:

1. **Analyze usage** - Run scripts/token_counter.py analyze
2. **Identify cacheable content** - System prompts, knowledge bases, history
3. **Add cache breakpoints** - Mark content with cache_control
4. **Monitor performance** - Track cache_read_input_tokens in responses
5. **Review caching guide** - See references/prompt-caching.md

## Implementation Patterns

### Pattern 1: Flask Streaming Endpoint

```python
from flask import Response, stream_with_context
import anthropic

client = anthropic.Anthropic(api_key="YOUR_API_KEY")

@app.route('/api/chat/stream', methods=['POST'])
def chat_stream():
    def generate():
        messages = request.json.get('messages')
        
        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=messages
        ) as stream:
            for event in stream:
                if event.type == "content_block_delta":
                    yield f"data: {json.dumps({'content': event.delta.text})}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream'
    )
```

### Pattern 2: Cached System Prompt

```python
system = [
    {
        "type": "text",
        "text": "You are a helpful AI assistant with company knowledge...",
        "cache_control": {"type": "ephemeral"}  # Cache this
    },
    {
        "type": "text",
        "text": large_knowledge_base_content,
        "cache_control": {"type": "ephemeral"}  # Cache this too
    }
]

response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    system=system,
    messages=messages
)

# Check cache savings
print(f"Cache read tokens: {response.usage.cache_read_input_tokens}")
```

### Pattern 3: Tool Use Flow

```python
# 1. Define tool
tools = [{
    "name": "search_files",
    "description": "Search through uploaded files",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string"}
        },
        "required": ["query"]
    }
}]

# 2. Initial request
response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    tools=tools,
    messages=[{"role": "user", "content": "Find my sales reports"}]
)

# 3. Handle tool use
if response.stop_reason == "tool_use":
    tool_use = next(b for b in response.content if b.type == "tool_use")
    
    # Execute tool
    result = execute_search(tool_use.input["query"])
    
    # 4. Return results
    follow_up = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        tools=tools,
        messages=[
            {"role": "user", "content": "Find my sales reports"},
            {"role": "assistant", "content": response.content},
            {
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "content": result
                }]
            }
        ]
    )
```

## Reference Documentation

Comprehensive guides in references/ directory:

- **api-reference.md** - Complete Claude API documentation
- **streaming-patterns.md** - SSE implementation for Flask/JavaScript
- **conversation-management.md** - Multi-turn conversation strategies
- **function-calling.md** - Tool use patterns and examples
- **prompt-caching.md** - Cost optimization with caching
- **migration-guide.md** - OpenAI to Claude migration complete guide

Read relevant references when:
- First implementing a feature (read all relevant docs)
- Debugging issues (search for error patterns)
- Optimizing performance (review caching strategies)

## Scripts

Production-ready utilities in scripts/ directory:

**migrate_openai_to_claude.py** - Convert OpenAI requests to Claude format
```bash
python scripts/migrate_openai_to_claude.py openai_request.json
```

**test_streaming.py** - Validate streaming implementation
```bash
export ANTHROPIC_API_KEY="your-key"
python scripts/test_streaming.py
```

**token_counter.py** - Estimate costs and analyze caching opportunities
```bash
python scripts/token_counter.py analyze conversation.json
python scripts/token_counter.py cost 1000 500 claude-sonnet-4-20250514
```

## Templates

Ready-to-use templates in assets/ directory:

**Backend (Flask)**
- `backend-template/chat_endpoints.py` - Complete Flask blueprint with streaming, conversations, tools

**Frontend**
- `frontend-template/chat-ui.html` - Modern chat UI with Tailwind CSS, streaming support

**Database Schemas**
- `database-schemas/mongodb_models.py` - MongoEngine models for conversation management
- `database-schemas/sql_schema.sql` - SQL schema with SQLAlchemy examples

Customize templates for your application:
1. Copy template files to your project
2. Update import paths and model references
3. Adjust authentication/session management
4. Customize UI styling and branding

## Best Practices

### Authentication
- Store API keys in environment variables
- Use `x-api-key` header (not Authorization: Bearer)
- Include `anthropic-version: 2023-06-01` header

### Request Format
- **Always** include `max_tokens` (required, not optional)
- Separate system prompts from messages array
- Use only user/assistant roles in messages (no system)
- Enable streaming for better UX: `stream=True`

### Error Handling
- Catch `anthropic.RateLimitError` for 429 responses
- Retry with exponential backoff on 500/529 errors
- Validate message format (alternating user/assistant)
- Log API responses for debugging

### Performance
- Cache stable content (system prompts, knowledge bases)
- Use sliding window for long conversations (truncate old messages)
- Batch operations when possible
- Monitor token usage with TokenUsageLog

### Security
- Validate user input before sending to API
- Sanitize tool results before returning to users
- Implement rate limiting per user
- Never log sensitive data or API keys

## Debugging

### Common Issues

**Streaming not working**
- Check headers: `Cache-Control: no-cache`, `X-Accel-Buffering: no`
- Verify SSE format: `data: {json}\n\n`
- Run scripts/test_streaming.py for validation

**Tool use not triggering**
- Ensure clear tool descriptions
- Check input_schema validation
- Verify tools array in request
- Review stop_reason in response

**High costs**
- Run scripts/token_counter.py for analysis
- Implement prompt caching on stable content
- Truncate old conversation history
- Use Sonnet instead of Opus for routine tasks

**Context window exceeded**
- Implement conversation summarization
- Use sliding window truncation
- Cache and truncate appropriately
- Monitor conversation length

## Model Selection

Choose the right model for your use case:

- **claude-sonnet-4-20250514** - Best balance (recommended for production)
  - Input: $3/M tokens | Output: $15/M tokens
  - Fast, high quality, cost-effective

- **claude-opus-4-20250514** - Highest intelligence
  - Input: $15/M tokens | Output: $75/M tokens
  - Complex reasoning, creative tasks

- **claude-haiku-4-20250514** - Fastest and cheapest
  - Input: $0.80/M tokens | Output: $4/M tokens
  - Simple tasks, high volume

## OpenAI vs Claude Quick Reference

| Feature | OpenAI | Claude |
|---------|--------|--------|
| Endpoint | `/v1/chat/completions` | `/v1/messages` |
| Auth header | `Authorization: Bearer` | `x-api-key` + version header |
| System prompt | In messages array | Separate `system` param |
| Max tokens | Optional | **Required** |
| Functions | `functions` param | `tools` param |
| Function schema | `parameters` | `input_schema` |
| Response access | `.choices[0].message.content` | `.content[0].text` |

See references/migration-guide.md for complete migration instructions.

## Testing Checklist

Before deploying to production:

- [ ] API authentication working
- [ ] Streaming responses display correctly
- [ ] Conversation history maintained
- [ ] Tool use triggers and executes properly
- [ ] Tool results processed correctly
- [ ] Prompt caching implemented and monitored
- [ ] Error handling covers all API errors
- [ ] Rate limiting implemented
- [ ] Cost tracking functional
- [ ] Database indexes created
- [ ] Frontend handles disconnections
- [ ] Mobile responsive (if web UI)

## Support and Resources

**Official Documentation**
- https://docs.anthropic.com/claude/reference/messages_post
- https://docs.anthropic.com/claude/docs/tool-use
- https://docs.anthropic.com/claude/docs/prompt-caching

**This Skill's Resources**
- Reference documentation in references/
- Utility scripts in scripts/
- Production templates in assets/

**For Issues**
- Review error handling in backend-template
- Run test_streaming.py for streaming issues
- Check migration-guide.md for OpenAI conversion
- Analyze costs with token_counter.py
