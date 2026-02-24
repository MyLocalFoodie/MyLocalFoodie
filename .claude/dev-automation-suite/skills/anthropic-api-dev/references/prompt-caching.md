# Prompt Caching Strategies

## Overview

Prompt caching reduces costs by caching frequently reused content like system prompts, knowledge bases, and conversation history. Essential for cost-effective production deployments.

## How Prompt Caching Works

- **Cache writes**: 25% more expensive than base input tokens
- **Cache reads**: 90% cheaper than base input tokens  
- **Cache lifetime**: 5 minutes of inactivity
- **Minimum size**: 1024 tokens recommended for ROI
- **Break-even**: 2-3 cache hits for positive ROI

## Cache Breakpoint Placement

Mark content with `cache_control` to enable caching:

```python
{
    "type": "text",
    "text": "Content to cache...",
    "cache_control": {"type": "ephemeral"}
}
```

## Strategy 1: System Prompt Caching

### Basic Implementation

```python
import anthropic

client = anthropic.Anthropic(api_key="YOUR_API_KEY")

# Cache system prompt
system_prompt = [
    {
        "type": "text",
        "text": """You are an AI assistant for TechCorp. 

Company Information:
- Founded: 2020
- Products: SaaS platform for project management
- Key features: Real-time collaboration, analytics, integrations

Guidelines:
- Always be professional and helpful
- Provide specific examples when possible
- Ask clarifying questions when needed
""",
        "cache_control": {"type": "ephemeral"}  # Cache this
    }
]

response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=1024,
    system=system_prompt,
    messages=[{"role": "user", "content": "Tell me about your features"}]
)

# Check cache usage
print(f"Cache creation tokens: {response.usage.cache_creation_input_tokens}")
print(f"Cache read tokens: {response.usage.cache_read_input_tokens}")
```

### Dynamic System Prompts

```python
def create_cached_system_prompt(user_profile, knowledge_base):
    """Build system prompt with multiple cache breakpoints."""
    return [
        {
            "type": "text",
            "text": f"""You are a helpful assistant.

User Profile:
- Name: {user_profile['name']}
- Preferences: {user_profile['preferences']}
- Role: {user_profile['role']}
""",
            "cache_control": {"type": "ephemeral"}  # Cache user context
        },
        {
            "type": "text",
            "text": knowledge_base,
            "cache_control": {"type": "ephemeral"}  # Cache knowledge base
        }
    ]
```

## Strategy 2: Knowledge Base Caching

### Large Knowledge Base

```python
def load_knowledge_base():
    """Load and format knowledge base for caching."""
    # Load from database/files
    products = load_product_catalog()
    policies = load_company_policies()
    faq = load_faq()
    
    knowledge_base = f"""
# Company Knowledge Base

## Products
{format_products(products)}

## Policies
{format_policies(policies)}

## FAQ
{format_faq(faq)}
"""
    return knowledge_base

# Create message with cached knowledge
def query_with_knowledge(user_question):
    kb = load_knowledge_base()
    
    system = [
        {
            "type": "text",
            "text": "You are a helpful assistant with access to company knowledge.",
        },
        {
            "type": "text", 
            "text": kb,
            "cache_control": {"type": "ephemeral"}  # Cache entire KB
        }
    ]
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2048,
        system=system,
        messages=[{"role": "user", "content": user_question}]
    )
    
    return response
```

### Versioned Knowledge Base

```python
class KnowledgeBaseCache:
    """Manage knowledge base versions for caching."""
    
    def __init__(self):
        self.version = None
        self.content = None
        self.last_updated = None
    
    def get_cached_kb(self):
        """Get current KB version with cache control."""
        # Check if KB needs refresh
        current_version = self._get_kb_version()
        
        if current_version != self.version:
            self.content = self._load_kb()
            self.version = current_version
            self.last_updated = datetime.utcnow()
        
        return [
            {
                "type": "text",
                "text": f"Knowledge Base (v{self.version}):\n\n{self.content}",
                "cache_control": {"type": "ephemeral"}
            }
        ]
    
    def _get_kb_version(self):
        """Get current KB version from database."""
        kb_meta = KnowledgeBaseMeta.objects.first()
        return kb_meta.version if kb_meta else "1.0"
    
    def _load_kb(self):
        """Load KB content from database."""
        return load_knowledge_base()

# Global instance
kb_cache = KnowledgeBaseCache()

# Use in requests
def handle_query(question):
    system = [
        {"type": "text", "text": "You are a helpful assistant."}
    ] + kb_cache.get_cached_kb()
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2048,
        system=system,
        messages=[{"role": "user", "content": question}]
    )
    return response
```

## Strategy 3: Conversation History Caching

### Cache Recent Messages

```python
def create_message_with_cached_history(conversation_id, new_message, cache_last_n=10):
    """Cache recent conversation history."""
    conversation = Conversation.objects.get(id=conversation_id)
    messages = []
    
    # Add older messages (not cached)
    older_messages = conversation.messages[:-cache_last_n]
    for msg in older_messages:
        messages.append({
            "role": msg.role,
            "content": msg.content
        })
    
    # Add recent messages (cached)
    recent_messages = conversation.messages[-cache_last_n:]
    for msg in recent_messages:
        messages.append({
            "role": msg.role,
            "content": [
                {
                    "type": "text",
                    "text": msg.content,
                    "cache_control": {"type": "ephemeral"}
                }
            ]
        })
    
    # Add new user message
    messages.append({
        "role": "user",
        "content": new_message
    })
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=messages
    )
    
    return response
```

### Sliding Window Cache

```python
class ConversationCache:
    """Manage conversation caching with sliding window."""
    
    CACHE_WINDOW_SIZE = 4096  # Tokens to cache
    
    def get_cached_messages(self, conversation_id):
        """Get messages with optimal cache placement."""
        conversation = Conversation.objects.get(id=conversation_id)
        
        # Calculate token counts
        messages_with_tokens = [
            (msg, self._estimate_tokens(msg.content))
            for msg in conversation.messages
        ]
        
        # Find cache boundary
        cached_tokens = 0
        cache_start_idx = len(messages_with_tokens)
        
        for i in range(len(messages_with_tokens) - 1, -1, -1):
            msg, tokens = messages_with_tokens[i]
            if cached_tokens + tokens > self.CACHE_WINDOW_SIZE:
                break
            cached_tokens += tokens
            cache_start_idx = i
        
        # Format messages
        formatted = []
        for i, (msg, _) in enumerate(messages_with_tokens):
            content = msg.content
            
            # Add cache control to messages in window
            if i >= cache_start_idx:
                content = [
                    {
                        "type": "text",
                        "text": msg.content,
                        "cache_control": {"type": "ephemeral"}
                    }
                ]
            
            formatted.append({
                "role": msg.role,
                "content": content
            })
        
        return formatted
    
    def _estimate_tokens(self, text):
        """Estimate token count."""
        return len(text) // 4

cache_manager = ConversationCache()
```

## Strategy 4: Tool Definitions Caching

Cache tool definitions for repeated use:

```python
def get_cached_tools():
    """Get tool definitions with caching."""
    # Define all tools
    tools = [
        {
            "name": "search_files",
            "description": "Search uploaded documents",
            "input_schema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                },
                "required": ["query"]
            }
        },
        # ... more tools
    ]
    
    # Convert to cached format for system prompt
    tools_description = format_tools_for_caching(tools)
    
    system = [
        {
            "type": "text",
            "text": "You are a helpful assistant with access to tools.",
        },
        {
            "type": "text",
            "text": f"Available tools:\n{tools_description}",
            "cache_control": {"type": "ephemeral"}
        }
    ]
    
    return system, tools
```

## Strategy 5: Multi-Breakpoint Optimization

Optimize multiple cache breakpoints:

```python
def create_optimized_request(conversation_id, user_message):
    """Create request with optimized cache breakpoints."""
    conversation = Conversation.objects.get(id=conversation_id)
    
    # Breakpoint 1: Static system context
    system_context = """You are an AI assistant for TechCorp.
Always be professional and follow company guidelines."""
    
    # Breakpoint 2: User profile (changes occasionally)
    user = User.objects.get(id=conversation.user_id)
    user_context = f"""User: {user.name}
Role: {user.role}
Preferences: {user.preferences}"""
    
    # Breakpoint 3: Knowledge base (changes daily)
    knowledge_base = load_knowledge_base()
    
    # Breakpoint 4: Recent conversation (changes each message)
    recent_messages = conversation.messages[-5:]
    
    # Build system with cache breakpoints
    system = [
        {
            "type": "text",
            "text": system_context,
            "cache_control": {"type": "ephemeral"}
        },
        {
            "type": "text",
            "text": user_context,
            "cache_control": {"type": "ephemeral"}
        },
        {
            "type": "text",
            "text": knowledge_base,
            "cache_control": {"type": "ephemeral"}
        }
    ]
    
    # Format messages with cache on recent history
    messages = []
    for msg in recent_messages:
        messages.append({
            "role": msg.role,
            "content": [
                {
                    "type": "text",
                    "text": msg.content,
                    "cache_control": {"type": "ephemeral"}
                }
            ]
        })
    
    messages.append({
        "role": "user",
        "content": user_message
    })
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=system,
        messages=messages
    )
    
    return response
```

## Monitoring Cache Performance

```python
class CacheMetrics:
    """Track cache performance metrics."""
    
    @staticmethod
    def log_cache_usage(response, request_type):
        """Log cache metrics from API response."""
        usage = response.usage
        
        metrics = {
            "request_type": request_type,
            "input_tokens": usage.input_tokens,
            "cache_creation_tokens": getattr(usage, 'cache_creation_input_tokens', 0),
            "cache_read_tokens": getattr(usage, 'cache_read_input_tokens', 0),
            "output_tokens": usage.output_tokens,
            "timestamp": datetime.utcnow()
        }
        
        # Calculate costs
        COST_INPUT = 0.003  # per 1K tokens
        COST_CACHE_WRITE = 0.00375  # 25% more
        COST_CACHE_READ = 0.0003  # 90% cheaper
        COST_OUTPUT = 0.015
        
        base_cost = (usage.input_tokens * COST_INPUT / 1000)
        cache_write_cost = (metrics["cache_creation_tokens"] * COST_CACHE_WRITE / 1000)
        cache_read_cost = (metrics["cache_read_tokens"] * COST_CACHE_READ / 1000)
        output_cost = (usage.output_tokens * COST_OUTPUT / 1000)
        
        metrics["total_cost"] = base_cost + cache_write_cost + cache_read_cost + output_cost
        metrics["cache_savings"] = (
            (metrics["cache_read_tokens"] * COST_INPUT / 1000) -
            (metrics["cache_read_tokens"] * COST_CACHE_READ / 1000)
        )
        
        # Store metrics
        CacheUsageLog.objects.create(**metrics)
        
        return metrics
    
    @staticmethod
    def get_cache_efficiency_report(user_id, days=7):
        """Generate cache efficiency report."""
        since = datetime.utcnow() - timedelta(days=days)
        
        logs = CacheUsageLog.objects(
            user_id=user_id,
            timestamp__gte=since
        )
        
        total_requests = logs.count()
        total_cache_reads = sum(log.cache_read_tokens for log in logs)
        total_savings = sum(log.cache_savings for log in logs)
        
        return {
            "period_days": days,
            "total_requests": total_requests,
            "cache_hit_rate": total_cache_reads / (total_cache_reads + sum(log.input_tokens for log in logs)),
            "total_savings_usd": total_savings,
            "avg_savings_per_request": total_savings / total_requests if total_requests > 0 else 0
        }
```

## Best Practices

1. **Cache stable content first**: System prompts, knowledge bases
2. **Use multiple breakpoints**: Optimize for different update frequencies
3. **Monitor cache hits**: Track cache_read_input_tokens in responses
4. **Minimum 1024 tokens**: Smaller caches aren't cost-effective
5. **Consider TTL**: 5-minute cache lifetime, plan request patterns
6. **Version knowledge bases**: Bust cache when content updates
7. **Profile before optimizing**: Measure actual token usage patterns
