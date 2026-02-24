---
name: openai-integration
description: Build production-ready OpenAI GPT integrations for Flask applications. Use when developing chat features, AI assistants, streaming responses, function calling, or migrating between Chat Completions and Responses APIs. Provides complete Flask-MongoDB-Tailwind implementations with error handling, caching, and rate limiting.
---

# OpenAI Integration for Flask Applications

Comprehensive guidance for integrating OpenAI's GPT models into Flask-based applications with MongoDB, Tailwind CSS, and vanilla JavaScript frontends.

## When to Use This Skill

Use this skill when:
- Implementing OpenAI chat features in Flask applications
- Building AI assistants or chatbots with streaming responses
- Integrating function calling and tool use patterns
- Creating structured output systems with JSON schemas
- Migrating from Chat Completions to Responses API
- Implementing multi-turn conversations with context management
- Adding AI-powered features to existing Flask infrastructure
- Building production-ready integrations with proper error handling, caching, and rate limiting

## Core Capabilities

### API Support
- **Chat Completions API** (legacy) - Full implementation with streaming, function calling
- **Responses API** (recommended) - Modern interface with built-in tools and state management
- **Migration patterns** - Seamless transition between APIs

### Features
- Streaming responses with Server-Sent Events (SSE)
- Function calling and tool integration
- Structured outputs with JSON Schema validation
- Multi-turn conversation management
- Error handling with exponential backoff
- Redis caching for cost optimization
- Rate limiting and quota management
- MongoDB storage for conversation history

### Frontend Integration
- Vanilla JavaScript chat widgets
- Tailwind CSS styling
- Real-time streaming UI updates
- Function call visualization
- Error handling and retry logic

## Implementation Approach

### Step 1: Review Architecture Patterns

Reference `references/api_patterns.md` to understand:
- Differences between Chat Completions and Responses APIs
- When to use each API
- Migration paths and compatibility

### Step 2: Initialize OpenAI Client

Use `scripts/openai_client.py` as the foundation. This production-ready client provides:
- Automatic retry logic with exponential backoff
- Rate limit handling
- Response caching with Redis
- Error classification and handling
- Token usage tracking
- Multiple model support (GPT-4o, GPT-4o-mini, o1-preview, o1-mini)

Key features:
```python
# Streaming responses
async for chunk in client.stream_chat(messages):
    yield chunk

# Function calling
response = await client.chat_with_functions(
    messages=messages,
    functions=available_functions
)

# Structured outputs
response = await client.structured_completion(
    prompt=prompt,
    schema=output_schema
)
```

### Step 3: Implement Flask Routes

Use `assets/backend_integration.py` as a template for:
- Chat completion endpoints
- Streaming SSE endpoints
- Function calling handlers
- Conversation management
- Error handling middleware

Routes follow Flask best practices:
- Blueprint organization
- Request validation with WTForms
- MongoDB integration with MongoEngine
- CORS configuration
- Authentication with JWT

### Step 4: Build Frontend Interface

Use `assets/chat_interface.html` and `assets/chat_widget.js` for:
- Chat UI components with Tailwind CSS
- Streaming message handling
- Function call visualization
- Error display and retry mechanisms
- Conversation persistence

### Step 5: Configure Error Handling

Reference `references/error_handling.md` for:
- Retry strategies (exponential backoff, jitter)
- Rate limit detection and handling
- Fallback model configuration
- Circuit breaker patterns
- Graceful degradation

### Step 6: Optimize Performance

Reference `references/best_practices.md` for:
- Semantic caching strategies
- Token optimization techniques
- Model selection guidelines
- Cost monitoring and budgets
- Prompt engineering tips

## Resource Reference

### Scripts (`scripts/`)

**`openai_client.py`** - Production-ready OpenAI client wrapper
- Handles both Chat Completions and Responses APIs
- Includes retry logic, caching, rate limiting
- Supports streaming, function calling, structured outputs
- Token tracking and cost calculation

**`streaming_handler.py`** - Server-Sent Events (SSE) streaming utilities
- Flask SSE response generator
- Chunk processing and formatting
- Error handling in streams
- Connection management

**`function_calling.py`** - Function calling implementation patterns
- Function registry and validation
- Automatic function execution
- Response formatting
- Tool use patterns for Responses API

### References (`references/`)

**`api_patterns.md`** - Comprehensive API comparison and migration guide
- Chat Completions vs Responses API differences
- Request/response structure examples
- Migration checklist and code updates
- Best practices for each API

**`error_handling.md`** - Production error handling strategies
- OpenAI error types and handling
- Retry policies and backoff strategies
- Rate limit management
- Monitoring and alerting

**`best_practices.md`** - Optimization and production readiness
- Caching strategies (semantic, response)
- Token optimization techniques
- Model selection criteria
- Prompt engineering guidelines
- Security considerations
- Cost management

### Assets (`assets/`)

**`backend_integration.py`** - Complete Flask blueprint example
- Chat endpoint implementations
- Streaming routes with SSE
- Function calling handlers
- MongoDB conversation models
- Error handling middleware
- CORS and authentication setup

**`chat_interface.html`** - Production-ready chat UI template
- Tailwind CSS styling
- Responsive design
- Message rendering
- Function call display
- Error states and loading indicators

**`chat_widget.js`** - Vanilla JavaScript chat client
- Streaming message handling
- Function call processing
- Error recovery
- Conversation persistence
- Event handling

## Implementation Workflow

1. **Initialize Client**: Copy and customize `scripts/openai_client.py` with API keys and configuration
2. **Setup Database Models**: Define MongoDB models for conversations, messages, and user context
3. **Create Flask Blueprint**: Use `assets/backend_integration.py` as template for API routes
4. **Implement Frontend**: Integrate `assets/chat_interface.html` and `assets/chat_widget.js` into application
5. **Configure Caching**: Setup Redis for response caching and rate limiting
6. **Add Error Handling**: Implement retry logic and fallback strategies from `references/error_handling.md`
7. **Optimize Performance**: Apply caching and token optimization from `references/best_practices.md`
8. **Test Integration**: Validate streaming, function calling, and error scenarios
9. **Monitor Production**: Setup logging, metrics, and cost tracking

## Code Generation Guidelines

When generating OpenAI integration code:

1. **Always include error handling** - Never skip try-catch blocks, implement retries
2. **Use async/await patterns** - OpenAI calls are I/O bound, use async throughout
3. **Implement streaming properly** - Use generators for SSE, handle connection drops
4. **Validate inputs** - Check message structure, function parameters, schema compliance
5. **Track token usage** - Log tokens consumed, implement budget checks
6. **Cache intelligently** - Use semantic caching for similar queries
7. **Handle rate limits** - Implement exponential backoff, queue requests
8. **Secure API keys** - Use environment variables, never hardcode
9. **Log appropriately** - Track requests, errors, latency, costs
10. **Test edge cases** - Empty responses, malformed JSON, timeout scenarios

## Model Selection

**GPT-4o** - Best for complex reasoning, multi-step tasks, tool use  
**GPT-4o-mini** - Cost-effective for simple tasks, high-volume applications  
**o1-preview** - Advanced reasoning for complex problems (Responses API only)  
**o1-mini** - Efficient reasoning for coding and STEM tasks (Responses API only)

Always start with GPT-4o-mini and upgrade only when needed. Monitor token costs and adjust based on requirements.

## Integration Patterns

### Basic Chat
```python
response = await client.chat_completion(
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message}
    ]
)
```

### Streaming Chat
```python
async def stream_response():
    async for chunk in client.stream_chat(messages):
        yield f"data: {json.dumps(chunk)}\n\n"
```

### Function Calling
```python
response = await client.chat_with_functions(
    messages=messages,
    functions=function_definitions,
    auto_execute=True
)
```

### Structured Output
```python
response = await client.structured_completion(
    prompt=prompt,
    schema={
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "age": {"type": "number"}
        },
        "required": ["name", "age"]
    }
)
```

## Next Steps After Implementation

1. **Test streaming performance** - Verify latency and connection stability
2. **Implement monitoring** - Track costs, latency, error rates
3. **Setup alerts** - Budget thresholds, error rate spikes
4. **Optimize prompts** - Use prompt engineering techniques from best practices
5. **Gather feedback** - Iterate on user experience and model responses
