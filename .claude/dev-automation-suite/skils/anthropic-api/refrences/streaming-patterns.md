# Streaming Response Patterns

## Overview

Streaming provides real-time response chunks via Server-Sent Events (SSE), enabling responsive chat UIs. Essential for production chat applications.

## Basic Streaming Setup

### Python (anthropic SDK)

```python
import anthropic

client = anthropic.Anthropic(api_key="YOUR_API_KEY")

# Enable streaming with stream=True
stream = client.messages.stream(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    messages=[{"role": "user", "content": "Tell me a story"}]
)

# Process stream events
with stream as events:
    for event in events:
        if event.type == "content_block_delta":
            print(event.delta.text, end="", flush=True)
```

### Python (requests library)

```python
import requests
import json

def stream_claude_response(messages):
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": "YOUR_API_KEY",
        "anthropic-version": "2023-06-01",
        "content-type": "application/json"
    }
    
    payload = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 4096,
        "messages": messages,
        "stream": True
    }
    
    response = requests.post(url, headers=headers, json=payload, stream=True)
    
    for line in response.iter_lines():
        if line:
            line = line.decode('utf-8')
            if line.startswith('data: '):
                data = json.loads(line[6:])  # Remove 'data: ' prefix
                
                if data['type'] == 'content_block_delta':
                    if 'text' in data['delta']:
                        yield data['delta']['text']
                
                elif data['type'] == 'message_stop':
                    break
```

## Flask Backend Integration

### SSE Endpoint

```python
from flask import Flask, Response, request, stream_with_context
import anthropic
import json

app = Flask(__name__)
client = anthropic.Anthropic(api_key="YOUR_API_KEY")

@app.route('/api/chat/stream', methods=['POST'])
def chat_stream():
    """Stream Claude responses via SSE."""
    data = request.json
    messages = data.get('messages', [])
    
    def generate():
        try:
            # Create streaming response
            with client.messages.stream(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                messages=messages
            ) as stream:
                for event in stream:
                    if event.type == "content_block_delta":
                        # Send text chunks
                        chunk = {
                            "type": "text",
                            "content": event.delta.text
                        }
                        yield f"data: {json.dumps(chunk)}\n\n"
                    
                    elif event.type == "message_stop":
                        # Send completion signal
                        yield f"data: {json.dumps({'type': 'done'})}\n\n"
                        
        except Exception as e:
            # Send error
            error = {
                "type": "error",
                "message": str(e)
            }
            yield f"data: {json.dumps(error)}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'  # Disable nginx buffering
        }
    )
```

### With Conversation History

```python
from app.models import Conversation, Message

@app.route('/api/chat/stream/<conversation_id>', methods=['POST'])
def chat_stream_with_history(conversation_id):
    """Stream with conversation history management."""
    
    def generate():
        try:
            # Load conversation history
            conversation = Conversation.objects.get(id=conversation_id)
            messages = [
                {
                    "role": msg.role,
                    "content": msg.content
                }
                for msg in conversation.messages
            ]
            
            # Add new user message
            user_message = request.json.get('message')
            messages.append({"role": "user", "content": user_message})
            
            # Save user message
            Message(
                conversation=conversation,
                role="user",
                content=user_message
            ).save()
            
            # Stream response
            assistant_content = ""
            with client.messages.stream(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                messages=messages
            ) as stream:
                for event in stream:
                    if event.type == "content_block_delta":
                        text = event.delta.text
                        assistant_content += text
                        
                        yield f"data: {json.dumps({'type': 'text', 'content': text})}\n\n"
                    
                    elif event.type == "message_stop":
                        # Save assistant response
                        Message(
                            conversation=conversation,
                            role="assistant",
                            content=assistant_content
                        ).save()
                        
                        yield f"data: {json.dumps({'type': 'done'})}\n\n"
                        
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'}
    )
```

## Frontend Integration

### JavaScript EventSource

```javascript
// Basic streaming connection
const eventSource = new EventSource('/api/chat/stream', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify({
        messages: [
            { role: 'user', content: 'Hello!' }
        ]
    })
});

eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    if (data.type === 'text') {
        appendToMessage(data.content);
    } else if (data.type === 'done') {
        eventSource.close();
        markMessageComplete();
    } else if (data.type === 'error') {
        console.error('Stream error:', data.message);
        eventSource.close();
    }
};

eventSource.onerror = (error) => {
    console.error('EventSource failed:', error);
    eventSource.close();
};
```

### Fetch API with ReadableStream

```javascript
async function streamChat(messages) {
    const response = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ messages })
    });
    
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    
    while (true) {
        const { done, value } = await reader.read();
        
        if (done) break;
        
        // Decode chunk
        const chunk = decoder.decode(value);
        
        // Parse SSE format
        const lines = chunk.split('\n');
        for (const line of lines) {
            if (line.startsWith('data: ')) {
                const data = JSON.parse(line.slice(6));
                
                if (data.type === 'text') {
                    appendToMessage(data.content);
                } else if (data.type === 'done') {
                    return;
                }
            }
        }
    }
}
```

### React Hook

```javascript
import { useState, useEffect } from 'react';

function useClaudeStream(conversationId) {
    const [messages, setMessages] = useState([]);
    const [streaming, setStreaming] = useState(false);
    
    const sendMessage = async (content) => {
        // Add user message
        const userMsg = { role: 'user', content };
        setMessages(prev => [...prev, userMsg]);
        
        // Start streaming
        setStreaming(true);
        let assistantContent = '';
        
        const response = await fetch(`/api/chat/stream/${conversationId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: content })
        });
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        
        // Add placeholder for assistant message
        setMessages(prev => [...prev, { role: 'assistant', content: '' }]);
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const data = JSON.parse(line.slice(6));
                    
                    if (data.type === 'text') {
                        assistantContent += data.content;
                        
                        // Update last message
                        setMessages(prev => {
                            const updated = [...prev];
                            updated[updated.length - 1].content = assistantContent;
                            return updated;
                        });
                    } else if (data.type === 'done') {
                        setStreaming(false);
                    }
                }
            }
        }
    };
    
    return { messages, streaming, sendMessage };
}
```

## Streaming with Tool Use

```python
@app.route('/api/chat/stream/tools', methods=['POST'])
def chat_stream_tools():
    """Stream responses with tool use support."""
    
    def generate():
        messages = request.json.get('messages', [])
        tools = request.json.get('tools', [])
        
        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=messages,
            tools=tools
        ) as stream:
            for event in stream:
                if event.type == "content_block_start":
                    if event.content_block.type == "tool_use":
                        # Signal tool use started
                        yield f"data: {json.dumps({
                            'type': 'tool_start',
                            'tool_name': event.content_block.name,
                            'tool_id': event.content_block.id
                        })}\n\n"
                
                elif event.type == "content_block_delta":
                    if hasattr(event.delta, 'text'):
                        # Text content
                        yield f"data: {json.dumps({
                            'type': 'text',
                            'content': event.delta.text
                        })}\n\n"
                    elif hasattr(event.delta, 'partial_json'):
                        # Tool input streaming
                        yield f"data: {json.dumps({
                            'type': 'tool_input',
                            'content': event.delta.partial_json
                        })}\n\n"
                
                elif event.type == "content_block_stop":
                    # Tool use complete
                    if hasattr(stream.current_content_block, 'name'):
                        yield f"data: {json.dumps({'type': 'tool_stop'})}\n\n"
                
                elif event.type == "message_stop":
                    yield f"data: {json.dumps({'type': 'done'})}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream'
    )
```

## Error Handling

### Connection Timeout
```python
from flask import g
import signal

def timeout_handler(signum, frame):
    raise TimeoutError("Stream timeout")

@app.route('/api/chat/stream', methods=['POST'])
def chat_stream():
    def generate():
        # Set timeout
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(60)  # 60 second timeout
        
        try:
            with client.messages.stream(...) as stream:
                for event in stream:
                    yield process_event(event)
        except TimeoutError:
            yield f"data: {json.dumps({'type': 'error', 'message': 'Timeout'})}\n\n"
        finally:
            signal.alarm(0)  # Cancel alarm
```

### Reconnection Logic (Frontend)
```javascript
function streamWithRetry(messages, maxRetries = 3) {
    let retries = 0;
    
    const attempt = () => {
        const eventSource = new EventSource('/api/chat/stream');
        
        eventSource.onerror = (error) => {
            eventSource.close();
            
            if (retries < maxRetries) {
                retries++;
                setTimeout(attempt, 1000 * retries); // Exponential backoff
            } else {
                console.error('Max retries exceeded');
            }
        };
        
        return eventSource;
    };
    
    return attempt();
}
```

## Performance Optimization

### Chunk Buffering
```python
def generate():
    buffer = ""
    buffer_size = 50  # Characters
    
    with client.messages.stream(...) as stream:
        for event in stream:
            if event.type == "content_block_delta":
                buffer += event.delta.text
                
                # Send when buffer reaches size
                if len(buffer) >= buffer_size:
                    yield f"data: {json.dumps({'type': 'text', 'content': buffer})}\n\n"
                    buffer = ""
        
        # Send remaining buffer
        if buffer:
            yield f"data: {json.dumps({'type': 'text', 'content': buffer})}\n\n"
```

### Rate Limiting
```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["50 per minute"]
)

@app.route('/api/chat/stream', methods=['POST'])
@limiter.limit("10 per minute")  # More restrictive for streaming
def chat_stream():
    # ...
```
