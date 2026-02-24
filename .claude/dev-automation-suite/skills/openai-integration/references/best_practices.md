# OpenAI Integration Best Practices

## Caching Strategies

### Semantic Caching

```python
import hashlib
from redis import Redis

class SemanticCache:
    """Cache responses based on semantic similarity."""
    
    def __init__(self, redis_client: Redis, embedding_model="text-embedding-3-small"):
        self.redis = redis_client
        self.embedding_model = embedding_model
        self.similarity_threshold = 0.95
    
    def _get_embedding(self, text: str) -> list:
        """Get embedding for text."""
        response = openai.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def _cosine_similarity(self, a: list, b: list) -> float:
        """Calculate cosine similarity."""
        dot_product = sum(x * y for x, y in zip(a, b))
        mag_a = sum(x * x for x in a) ** 0.5
        mag_b = sum(x * x for x in b) ** 0.5
        return dot_product / (mag_a * mag_b)
    
    async def get(self, query: str):
        """Get cached response for similar query."""
        query_embedding = self._get_embedding(query)
        
        # Check cache for similar queries
        for key in self.redis.scan_iter("semantic_cache:*"):
            cached_data = json.loads(self.redis.get(key))
            cached_embedding = cached_data["embedding"]
            
            similarity = self._cosine_similarity(query_embedding, cached_embedding)
            if similarity >= self.similarity_threshold:
                return cached_data["response"]
        
        return None
    
    async def set(self, query: str, response: dict, ttl=3600):
        """Cache response with embedding."""
        embedding = self._get_embedding(query)
        key = f"semantic_cache:{hashlib.sha256(query.encode()).hexdigest()}"
        
        self.redis.setex(
            key,
            ttl,
            json.dumps({
                "query": query,
                "embedding": embedding,
                "response": response
            })
        )
```

### Response Caching

```python
def cache_key_from_request(messages, model, temperature):
    """Generate cache key from request parameters."""
    key_data = {
        "messages": messages,
        "model": model,
        "temperature": temperature
    }
    serialized = json.dumps(key_data, sort_keys=True)
    return f"openai:response:{hashlib.sha256(serialized.encode()).hexdigest()}"

async def get_with_cache(client, redis_client, messages, **kwargs):
    """Get completion with caching."""
    cache_key = cache_key_from_request(
        messages,
        kwargs.get("model", "gpt-4o-mini"),
        kwargs.get("temperature", 0.7)
    )
    
    # Check cache
    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)
    
    # Call API
    response = await client.chat.completions.create(
        messages=messages,
        **kwargs
    )
    
    # Cache response
    redis_client.setex(cache_key, 3600, json.dumps({
        "content": response.choices[0].message.content,
        "usage": dict(response.usage)
    }))
    
    return response
```

## Token Optimization

### Prompt Compression

```python
def compress_messages(messages, max_tokens=4000):
    """Compress message history to fit token limit."""
    # Keep system message
    system_msg = next((m for m in messages if m["role"] == "system"), None)
    other_msgs = [m for m in messages if m["role"] != "system"]
    
    # Keep most recent messages
    compressed = []
    total_tokens = 0
    
    for msg in reversed(other_msgs):
        msg_tokens = len(msg["content"]) // 4  # Rough estimate
        if total_tokens + msg_tokens > max_tokens:
            break
        compressed.insert(0, msg)
        total_tokens += msg_tokens
    
    if system_msg:
        compressed.insert(0, system_msg)
    
    return compressed

# Usage
messages = compress_messages(conversation_history, max_tokens=4000)
response = await client.chat.completions.create(messages=messages)
```

### Token Counting

```python
import tiktoken

def count_tokens(text: str, model: str = "gpt-4o") -> int:
    """Count tokens in text."""
    encoding = tiktoken.encoding_for_model(model)
    return len(encoding.encode(text))

def estimate_cost(prompt_tokens: int, completion_tokens: int, model: str):
    """Estimate cost of request."""
    pricing = {
        "gpt-4o": {"input": 2.50, "output": 10.00},
        "gpt-4o-mini": {"input": 0.150, "output": 0.600}
    }
    
    if model not in pricing:
        return 0.0
    
    input_cost = (prompt_tokens / 1_000_000) * pricing[model]["input"]
    output_cost = (completion_tokens / 1_000_000) * pricing[model]["output"]
    
    return input_cost + output_cost
```

## Model Selection

### Automatic Model Routing

```python
class ModelRouter:
    """Route requests to appropriate model based on complexity."""
    
    def __init__(self):
        self.complexity_threshold = 100
    
    def analyze_complexity(self, messages):
        """Analyze request complexity."""
        # Check for complex indicators
        complexity_score = 0
        
        user_message = messages[-1]["content"]
        
        # Long prompts
        if len(user_message) > 500:
            complexity_score += 30
        
        # Multiple questions
        if user_message.count("?") > 2:
            complexity_score += 20
        
        # Technical keywords
        technical_keywords = ["algorithm", "optimize", "analyze", "debug", "complex"]
        complexity_score += sum(10 for kw in technical_keywords if kw in user_message.lower())
        
        return complexity_score
    
    def select_model(self, messages):
        """Select appropriate model."""
        complexity = self.analyze_complexity(messages)
        
        if complexity > self.complexity_threshold:
            return "gpt-4o"
        else:
            return "gpt-4o-mini"

# Usage
router = ModelRouter()
model = router.select_model(messages)
response = await client.chat.completions.create(model=model, messages=messages)
```

## Prompt Engineering

### System Prompts

```python
SYSTEM_PROMPTS = {
    "assistant": """You are a helpful, harmless, and honest assistant. 
    Provide clear, concise responses. If you don't know something, say so.""",
    
    "code": """You are an expert programmer. Provide production-ready code with:
    - Error handling
    - Type hints
    - Docstrings
    - Example usage""",
    
    "analyst": """You are a data analyst. When analyzing data:
    1. Identify key patterns and trends
    2. Provide specific numbers
    3. Explain implications
    4. Suggest actionable insights"""
}
```

### Few-Shot Examples

```python
def create_few_shot_prompt(task_description, examples, user_input):
    """Create few-shot learning prompt."""
    messages = [
        {"role": "system", "content": task_description}
    ]
    
    # Add examples
    for example in examples:
        messages.append({"role": "user", "content": example["input"]})
        messages.append({"role": "assistant", "content": example["output"]})
    
    # Add actual request
    messages.append({"role": "user", "content": user_input})
    
    return messages

# Usage
examples = [
    {"input": "2 + 2", "output": "4"},
    {"input": "10 * 5", "output": "50"}
]
messages = create_few_shot_prompt(
    "You are a calculator. Only output the number result.",
    examples,
    "7 * 8"
)
```

## Security

### Input Sanitization

```python
import re

def sanitize_user_input(text: str) -> str:
    """Sanitize user input."""
    # Remove potential injection attempts
    text = re.sub(r'(?i)(ignore previous|disregard|system:)', '', text)
    
    # Limit length
    max_length = 5000
    text = text[:max_length]
    
    # Remove excessive whitespace
    text = ' '.join(text.split())
    
    return text

def validate_messages(messages: list) -> bool:
    """Validate message structure."""
    required_keys = {"role", "content"}
    valid_roles = {"system", "user", "assistant", "function"}
    
    for msg in messages:
        if not required_keys.issubset(msg.keys()):
            return False
        if msg["role"] not in valid_roles:
            return False
    
    return True
```

### API Key Management

```python
import os
from cryptography.fernet import Fernet

class SecureConfig:
    """Secure configuration management."""
    
    def __init__(self):
        self.cipher = Fernet(os.getenv("ENCRYPTION_KEY").encode())
    
    def get_api_key(self):
        """Get decrypted API key."""
        encrypted = os.getenv("OPENAI_API_KEY_ENCRYPTED")
        return self.cipher.decrypt(encrypted.encode()).decode()
    
    @staticmethod
    def validate_key_format(api_key: str) -> bool:
        """Validate API key format."""
        return api_key.startswith("sk-") and len(api_key) > 20
```

## Cost Management

### Budget Tracking

```python
class BudgetTracker:
    """Track and enforce spending limits."""
    
    def __init__(self, redis_client, daily_limit=100.0):
        self.redis = redis_client
        self.daily_limit = daily_limit
    
    def track_usage(self, cost: float):
        """Track usage and check budget."""
        today = datetime.now().strftime("%Y-%m-%d")
        key = f"budget:{today}"
        
        current = float(self.redis.get(key) or 0)
        new_total = current + cost
        
        # Set with expiry (2 days)
        self.redis.setex(key, 172800, str(new_total))
        
        if new_total > self.daily_limit:
            raise Exception(f"Daily budget exceeded: ${new_total:.2f} > ${self.daily_limit}")
        
        return new_total
    
    def get_remaining_budget(self) -> float:
        """Get remaining budget for today."""
        today = datetime.now().strftime("%Y-%m-%d")
        key = f"budget:{today}"
        current = float(self.redis.get(key) or 0)
        return max(0, self.daily_limit - current)
```

### Cost Optimization

```python
def optimize_request(messages, target_cost=0.01):
    """Optimize request to meet cost target."""
    # Estimate tokens
    prompt = "".join(m["content"] for m in messages)
    prompt_tokens = count_tokens(prompt)
    
    # Adjust max_tokens to stay under budget
    max_completion_tokens = 500
    estimated_cost = estimate_cost(prompt_tokens, max_completion_tokens, "gpt-4o-mini")
    
    if estimated_cost > target_cost:
        # Reduce max_tokens or switch model
        if prompt_tokens < 1000:
            max_completion_tokens = int(max_completion_tokens * (target_cost / estimated_cost))
        else:
            # Compress prompt
            messages = compress_messages(messages)
    
    return messages, max_completion_tokens
```

## Performance Monitoring

### Latency Tracking

```python
import time
from dataclasses import dataclass
from typing import List

@dataclass
class MetricPoint:
    timestamp: float
    latency_ms: float
    tokens: int
    cost: float
    model: str

class PerformanceMonitor:
    """Monitor OpenAI API performance."""
    
    def __init__(self):
        self.metrics: List[MetricPoint] = []
    
    async def track_request(self, func, *args, **kwargs):
        """Track request performance."""
        start = time.time()
        
        try:
            response = await func(*args, **kwargs)
            latency = (time.time() - start) * 1000
            
            self.metrics.append(MetricPoint(
                timestamp=time.time(),
                latency_ms=latency,
                tokens=response.usage.total_tokens,
                cost=estimate_cost(
                    response.usage.prompt_tokens,
                    response.usage.completion_tokens,
                    kwargs.get("model", "gpt-4o-mini")
                ),
                model=kwargs.get("model", "gpt-4o-mini")
            ))
            
            return response
        
        except Exception as e:
            logger.error(f"Request failed after {(time.time() - start) * 1000:.2f}ms: {e}")
            raise
    
    def get_stats(self, window=3600):
        """Get performance statistics."""
        now = time.time()
        recent = [m for m in self.metrics if now - m.timestamp < window]
        
        if not recent:
            return {}
        
        return {
            "total_requests": len(recent),
            "avg_latency_ms": sum(m.latency_ms for m in recent) / len(recent),
            "p95_latency_ms": sorted(m.latency_ms for m in recent)[int(len(recent) * 0.95)],
            "total_tokens": sum(m.tokens for m in recent),
            "total_cost": sum(m.cost for m in recent)
        }
```

## Database Integration

### Conversation Storage

```python
from mongoengine import Document, StringField, ListField, DateTimeField, IntField, FloatField

class Conversation(Document):
    """MongoDB model for conversations."""
    
    user_id = StringField(required=True, index=True)
    title = StringField(default="New Conversation")
    messages = ListField()
    model = StringField(default="gpt-4o-mini")
    total_tokens = IntField(default=0)
    total_cost = FloatField(default=0.0)
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'conversations',
        'indexes': [
            'user_id',
            '-created_at'
        ]
    }
    
    def add_message(self, role: str, content: str):
        """Add message to conversation."""
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat()
        })
        self.updated_at = datetime.utcnow()
        self.save()
    
    def update_usage(self, tokens: int, cost: float):
        """Update token and cost usage."""
        self.total_tokens += tokens
        self.total_cost += cost
        self.save()
```

## Production Checklist

- [ ] API keys stored securely in environment variables
- [ ] Rate limiting implemented
- [ ] Retry logic with exponential backoff
- [ ] Response caching configured
- [ ] Error handling and logging
- [ ] Cost tracking and budget limits
- [ ] Input validation and sanitization
- [ ] Performance monitoring
- [ ] Health check endpoints
- [ ] Conversation persistence
- [ ] Graceful degradation strategies
- [ ] Testing for edge cases
- [ ] Documentation updated
- [ ] Alerts configured for errors/budget
