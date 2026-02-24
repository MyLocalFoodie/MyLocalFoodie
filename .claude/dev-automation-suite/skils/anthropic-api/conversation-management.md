# Conversation Management Strategies

## Overview

Effective conversation management enables natural multi-turn dialogues while optimizing token usage and maintaining context. Critical for production chat applications.

## Conversation Data Models

### MongoDB Schema

```python
from mongoengine import Document, EmbeddedDocument, fields
from datetime import datetime

class Message(EmbeddedDocument):
    """Individual message in conversation."""
    role = fields.StringField(required=True, choices=['user', 'assistant'])
    content = fields.StringField(required=True)
    created_at = fields.DateTimeField(default=datetime.utcnow)
    token_count = fields.IntField()
    
    # For tool use messages
    tool_calls = fields.ListField(fields.DictField())
    tool_results = fields.ListField(fields.DictField())

class Conversation(Document):
    """Complete conversation thread."""
    user_id = fields.StringField(required=True, index=True)
    title = fields.StringField(default="New Conversation")
    messages = fields.ListField(fields.EmbeddedDocumentField(Message))
    
    # Metadata
    created_at = fields.DateTimeField(default=datetime.utcnow)
    updated_at = fields.DateTimeField(default=datetime.utcnow)
    
    # Token tracking
    total_tokens = fields.IntField(default=0)
    
    # System prompt (cached)
    system_prompt = fields.StringField()
    
    meta = {
        'collection': 'conversations',
        'indexes': [
            'user_id',
            '-updated_at',  # Sort by most recent
        ]
    }
    
    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)
```

### SQL Schema (Alternative)

```sql
CREATE TABLE conversations (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    title VARCHAR(255) DEFAULT 'New Conversation',
    system_prompt TEXT,
    total_tokens INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_updated_at (updated_at)
);

CREATE TABLE messages (
    id VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL,
    role ENUM('user', 'assistant') NOT NULL,
    content TEXT NOT NULL,
    token_count INTEGER,
    tool_calls JSON,
    tool_results JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    INDEX idx_conversation_id (conversation_id),
    INDEX idx_created_at (created_at)
);
```

## Conversation Management Patterns

### 1. Basic Multi-Turn Pattern

```python
def get_conversation_messages(conversation_id):
    """Retrieve messages formatted for Claude API."""
    conversation = Conversation.objects.get(id=conversation_id)
    
    return [
        {
            "role": msg.role,
            "content": msg.content
        }
        for msg in conversation.messages
    ]

def add_message_and_respond(conversation_id, user_message):
    """Add user message and get Claude response."""
    conversation = Conversation.objects.get(id=conversation_id)
    
    # Add user message
    conversation.messages.append(Message(
        role="user",
        content=user_message
    ))
    conversation.save()
    
    # Get all messages for API
    messages = get_conversation_messages(conversation_id)
    
    # Call Claude
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=messages
    )
    
    # Save assistant response
    conversation.messages.append(Message(
        role="assistant",
        content=response.content[0].text,
        token_count=response.usage.output_tokens
    ))
    conversation.total_tokens += response.usage.input_tokens + response.usage.output_tokens
    conversation.save()
    
    return response.content[0].text
```

### 2. Context Window Management

Long conversations can exceed context limits. Implement truncation strategies:

```python
MAX_CONTEXT_TOKENS = 150000  # Claude 4 context window
RESERVED_TOKENS = 10000      # Reserve for system prompt and response

def get_truncated_messages(conversation_id, max_tokens=MAX_CONTEXT_TOKENS):
    """Get messages within token budget, keeping most recent."""
    conversation = Conversation.objects.get(id=conversation_id)
    
    # Calculate approximate tokens (1 token ≈ 4 chars)
    def estimate_tokens(text):
        return len(text) // 4
    
    messages = []
    total_tokens = 0
    budget = max_tokens - RESERVED_TOKENS
    
    # Iterate from most recent to oldest
    for msg in reversed(conversation.messages):
        msg_tokens = estimate_tokens(msg.content)
        
        if total_tokens + msg_tokens > budget:
            break
        
        messages.insert(0, {
            "role": msg.role,
            "content": msg.content
        })
        total_tokens += msg_tokens
    
    return messages
```

### 3. Conversation Summarization

For very long conversations, summarize older messages:

```python
def summarize_old_messages(conversation_id, keep_recent=10):
    """Summarize older messages to reduce token usage."""
    conversation = Conversation.objects.get(id=conversation_id)
    
    if len(conversation.messages) <= keep_recent:
        return  # No need to summarize
    
    # Split into old and recent
    old_messages = conversation.messages[:-keep_recent]
    recent_messages = conversation.messages[-keep_recent:]
    
    # Create summary prompt
    summary_prompt = f"""Summarize this conversation history concisely:

{format_messages_for_summary(old_messages)}

Provide a brief summary of key points, decisions, and context."""
    
    # Get summary from Claude
    summary_response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        messages=[{"role": "user", "content": summary_prompt}]
    )
    
    summary = summary_response.content[0].text
    
    # Replace old messages with summary
    conversation.messages = [
        Message(role="user", content=f"[Previous conversation summary: {summary}]")
    ] + recent_messages
    
    conversation.save()
```

### 4. Branching Conversations

Allow users to fork conversations from any point:

```python
def branch_conversation(conversation_id, from_message_index):
    """Create new conversation branching from specific message."""
    original = Conversation.objects.get(id=conversation_id)
    
    # Create new conversation with messages up to branch point
    branch = Conversation(
        user_id=original.user_id,
        title=f"{original.title} (Branch)",
        system_prompt=original.system_prompt,
        messages=original.messages[:from_message_index + 1]
    )
    branch.save()
    
    return branch.id
```

## System Prompt Management

### Dynamic System Prompts

```python
def get_system_prompt(user_id, conversation_type="general"):
    """Generate dynamic system prompt based on user and context."""
    
    base_prompt = "You are a helpful AI assistant."
    
    # Add user-specific context
    user = User.objects.get(id=user_id)
    user_context = f"\nUser name: {user.name}"
    
    # Add conversation-specific instructions
    if conversation_type == "technical":
        type_context = "\nYou provide detailed technical explanations with code examples."
    elif conversation_type == "creative":
        type_context = "\nYou help with creative writing and brainstorming."
    else:
        type_context = ""
    
    return base_prompt + user_context + type_context
```

### Cached System Prompts

Use prompt caching for consistent system prompts:

```python
def create_message_with_cached_system(conversation_id, user_message):
    """Send message with cached system prompt."""
    conversation = Conversation.objects.get(id=conversation_id)
    
    # Format system prompt with cache control
    system = [
        {
            "type": "text",
            "text": conversation.system_prompt,
            "cache_control": {"type": "ephemeral"}
        }
    ]
    
    # Get messages
    messages = get_conversation_messages(conversation_id)
    messages.append({"role": "user", "content": user_message})
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=system,
        messages=messages
    )
    
    return response
```

## Conversation Titles

Auto-generate descriptive titles:

```python
def generate_conversation_title(conversation_id):
    """Generate descriptive title from first few messages."""
    conversation = Conversation.objects.get(id=conversation_id)
    
    # Get first user message
    first_message = next(
        (msg for msg in conversation.messages if msg.role == "user"),
        None
    )
    
    if not first_message:
        return "New Conversation"
    
    # Generate title
    title_prompt = f"""Generate a brief, descriptive title (4-6 words) for a conversation that starts with:
"{first_message.content[:200]}"

Respond with only the title, no quotes or punctuation."""
    
    response = client.messages.create(
        model="claude-haiku-4-20250514",  # Use fast model for titles
        max_tokens=50,
        messages=[{"role": "user", "content": title_prompt}]
    )
    
    title = response.content[0].text.strip()
    conversation.title = title
    conversation.save()
    
    return title
```

## Token Tracking

Track usage for cost management:

```python
def track_token_usage(conversation_id, response):
    """Track token usage from API response."""
    conversation = Conversation.objects.get(id=conversation_id)
    
    usage = response.usage
    
    # Update last message with token count
    if conversation.messages:
        conversation.messages[-1].token_count = usage.output_tokens
    
    # Update conversation totals
    conversation.total_tokens += usage.input_tokens + usage.output_tokens
    conversation.save()
    
    # Log for analytics
    TokenUsageLog.objects.create(
        user_id=conversation.user_id,
        conversation_id=conversation_id,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cache_creation_tokens=getattr(usage, 'cache_creation_input_tokens', 0),
        cache_read_tokens=getattr(usage, 'cache_read_input_tokens', 0)
    )
```

## Conversation List Management

```python
def get_user_conversations(user_id, limit=50, offset=0):
    """Get paginated conversation list."""
    conversations = Conversation.objects(
        user_id=user_id
    ).order_by('-updated_at').skip(offset).limit(limit)
    
    return [
        {
            "id": str(conv.id),
            "title": conv.title,
            "preview": conv.messages[-1].content[:100] if conv.messages else "",
            "updated_at": conv.updated_at.isoformat(),
            "message_count": len(conv.messages)
        }
        for conv in conversations
    ]

def search_conversations(user_id, query):
    """Search conversations by content."""
    conversations = Conversation.objects(
        user_id=user_id,
        messages__content__icontains=query
    ).order_by('-updated_at')
    
    return [format_conversation_preview(conv) for conv in conversations]
```

## Best Practices

1. **Validate message order**: Ensure alternating user/assistant roles
2. **Handle empty conversations**: Check message list before API calls
3. **Implement pagination**: Limit conversation list queries
4. **Auto-delete old conversations**: Clean up after 90 days
5. **Index efficiently**: Index user_id and updated_at for queries
6. **Stream updates**: Use WebSocket for real-time conversation sync
7. **Backup conversations**: Regular exports for user data portability
