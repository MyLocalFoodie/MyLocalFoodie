# Error Handling Strategies for OpenAI Integration

## Error Types

### OpenAI API Errors

```python
from openai import (
    APIError,                 # Base class for all API errors
    APIConnectionError,       # Network/connection issues
    APITimeoutError,         # Request timeout
    RateLimitError,          # Rate limit exceeded
    BadRequestError,         # Invalid request (400)
    AuthenticationError,     # Invalid API key (401)
    PermissionDeniedError,   # Insufficient permissions (403)
    NotFoundError,           # Resource not found (404)
    UnprocessableEntityError,# Validation error (422)
    InternalServerError,     # OpenAI server error (500+)
    APIStatusError           # Other status errors
)
```

### Error Categories

**Transient Errors** (retry recommended):
- `APIConnectionError` - Network issues
- `APITimeoutError` - Request timeout
- `RateLimitError` - Rate limiting
- `InternalServerError` - Server errors (500, 502, 503)

**Permanent Errors** (don't retry):
- `AuthenticationError` - Invalid API key
- `PermissionDeniedError` - No access
- `NotFoundError` - Invalid resource
- `BadRequestError` - Invalid parameters

## Retry Strategies

### Exponential Backoff

```python
import time
import random
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    retry=retry_if_exception_type((
        APIConnectionError,
        APITimeoutError,
        RateLimitError,
        InternalServerError
    ))
)
async def call_openai_with_retry(client, **kwargs):
    """Make OpenAI call with automatic retries."""
    return await client.chat.completions.create(**kwargs)
```

### Custom Retry Logic

```python
async def retry_with_backoff(func, max_retries=5):
    """Custom retry with exponential backoff and jitter."""
    for attempt in range(max_retries):
        try:
            return await func()
        except (APIConnectionError, APITimeoutError, RateLimitError) as e:
            if attempt == max_retries - 1:
                raise
            
            # Calculate backoff with jitter
            base_delay = min(2 ** attempt, 60)
            jitter = random.uniform(0, base_delay * 0.1)
            delay = base_delay + jitter
            
            logger.warning(f"Retry {attempt + 1}/{max_retries} after {delay:.2f}s: {e}")
            await asyncio.sleep(delay)
```

### Rate Limit Handling

```python
class RateLimitHandler:
    """Handle rate limiting with queue and backoff."""
    
    def __init__(self, rpm_limit=500, tpm_limit=150000):
        self.rpm_limit = rpm_limit
        self.tpm_limit = tpm_limit
        self.request_times = []
        self.token_usage = []
        self.lock = asyncio.Lock()
    
    async def acquire(self, estimated_tokens=1000):
        """Acquire permission to make request."""
        async with self.lock:
            now = time.time()
            
            # Remove old entries (>60 seconds)
            self.request_times = [t for t in self.request_times if now - t < 60]
            self.token_usage = [(t, tokens) for t, tokens in self.token_usage if now - t < 60]
            
            # Check limits
            current_rpm = len(self.request_times)
            current_tpm = sum(tokens for _, tokens in self.token_usage)
            
            # Wait if over limits
            if current_rpm >= self.rpm_limit:
                wait_time = 60 - (now - self.request_times[0])
                logger.warning(f"RPM limit reached, waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
            
            if current_tpm + estimated_tokens > self.tpm_limit:
                wait_time = 60 - (now - self.token_usage[0][0])
                logger.warning(f"TPM limit reached, waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
            
            # Record request
            self.request_times.append(now)
            self.token_usage.append((now, estimated_tokens))
```

## Error Recovery Patterns

### Circuit Breaker

```python
class CircuitBreaker:
    """Prevent cascading failures."""
    
    def __init__(self, failure_threshold=5, timeout=60):
        self.failure_count = 0
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
    
    async def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker."""
        if self.state == "open":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "half-open"
                logger.info("Circuit breaker half-open, trying request")
            else:
                raise Exception("Circuit breaker is open")
        
        try:
            result = await func(*args, **kwargs)
            
            if self.state == "half-open":
                self.state = "closed"
                self.failure_count = 0
                logger.info("Circuit breaker closed")
            
            return result
        
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = "open"
                logger.error("Circuit breaker opened")
            
            raise
```

### Fallback Models

```python
class FallbackChain:
    """Try multiple models in sequence."""
    
    def __init__(self, client):
        self.client = client
        self.models = ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"]
    
    async def complete_with_fallback(self, messages, **kwargs):
        """Try models in order until success."""
        last_error = None
        
        for model in self.models:
            try:
                logger.info(f"Trying model: {model}")
                response = await self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    **kwargs
                )
                return response
            
            except (APIError, RateLimitError) as e:
                last_error = e
                logger.warning(f"Model {model} failed: {e}")
                continue
        
        raise last_error or Exception("All models failed")
```

## Graceful Degradation

### Cached Responses

```python
async def get_completion_with_cache(client, messages, cache_key):
    """Return cached response if API fails."""
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages
        )
        
        # Cache successful response
        cache.set(cache_key, response, ttl=3600)
        return response
    
    except APIError as e:
        logger.error(f"API error, checking cache: {e}")
        
        # Try cache
        cached = cache.get(cache_key)
        if cached:
            logger.info("Returning cached response")
            return cached
        
        # No cache, return error
        raise
```

### Degraded Responses

```python
async def get_completion_degraded(client, messages, timeout=10):
    """Return partial response if timeout."""
    try:
        async with asyncio.timeout(timeout):
            return await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages
            )
    
    except asyncio.TimeoutError:
        logger.warning("Request timeout, returning degraded response")
        return {
            "content": "I'm experiencing delays. Please try again.",
            "degraded": True
        }
```

## Production Error Handling

### Flask Error Handlers

```python
from flask import jsonify
import logging

logger = logging.getLogger(__name__)

def register_error_handlers(app):
    """Register error handlers for OpenAI errors."""
    
    @app.errorhandler(RateLimitError)
    def handle_rate_limit(error):
        logger.error(f"Rate limit error: {error}")
        return jsonify({
            "error": "rate_limit_exceeded",
            "message": "Too many requests. Please try again later.",
            "retry_after": 60
        }), 429
    
    @app.errorhandler(AuthenticationError)
    def handle_auth_error(error):
        logger.error(f"Authentication error: {error}")
        return jsonify({
            "error": "authentication_failed",
            "message": "Invalid API key"
        }), 401
    
    @app.errorhandler(APIConnectionError)
    def handle_connection_error(error):
        logger.error(f"Connection error: {error}")
        return jsonify({
            "error": "service_unavailable",
            "message": "Unable to connect to AI service. Please try again."
        }), 503
    
    @app.errorhandler(APIError)
    def handle_api_error(error):
        logger.error(f"API error: {error}")
        return jsonify({
            "error": "api_error",
            "message": "An error occurred processing your request."
        }), 500
```

### Request Wrapper

```python
async def safe_completion(client, messages, **kwargs):
    """Safe wrapper with comprehensive error handling."""
    try:
        response = await call_openai_with_retry(
            client,
            messages=messages,
            **kwargs
        )
        return {"success": True, "data": response}
    
    except RateLimitError as e:
        return {
            "success": False,
            "error": "rate_limit",
            "message": "Rate limit exceeded",
            "retry_after": 60
        }
    
    except AuthenticationError:
        return {
            "success": False,
            "error": "authentication",
            "message": "Invalid API credentials"
        }
    
    except APIConnectionError:
        return {
            "success": False,
            "error": "connection",
            "message": "Service temporarily unavailable"
        }
    
    except APIError as e:
        logger.exception("Unexpected API error")
        return {
            "success": False,
            "error": "api_error",
            "message": "An unexpected error occurred"
        }
```

## Monitoring & Alerting

### Error Tracking

```python
class ErrorTracker:
    """Track error rates and patterns."""
    
    def __init__(self):
        self.errors = []
        self.error_counts = {}
    
    def record_error(self, error_type: str):
        """Record an error occurrence."""
        now = time.time()
        self.errors.append((now, error_type))
        self.error_counts[error_type] = self.error_counts.get(error_type, 0) + 1
        
        # Clean old errors (>1 hour)
        self.errors = [(t, e) for t, e in self.errors if now - t < 3600]
    
    def get_error_rate(self, window=300):
        """Get error rate per minute in time window."""
        now = time.time()
        recent = [t for t, _ in self.errors if now - t < window]
        return len(recent) / (window / 60)
    
    def should_alert(self, threshold=10):
        """Check if error rate exceeds threshold."""
        return self.get_error_rate() > threshold
```

### Health Check

```python
@app.route('/health/openai')
async def openai_health_check():
    """Check OpenAI API health."""
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "test"}],
            max_tokens=5
        )
        
        return jsonify({
            "status": "healthy",
            "latency_ms": response.usage.get("total_time", 0) * 1000
        })
    
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e)
        }), 503
```

## Best Practices

1. **Always use retry logic** for transient errors
2. **Implement rate limiting** to prevent hitting API limits
3. **Use circuit breakers** to prevent cascading failures
4. **Cache responses** when appropriate
5. **Log all errors** with context for debugging
6. **Monitor error rates** and set up alerts
7. **Implement graceful degradation** for better UX
8. **Test error scenarios** in development
9. **Have fallback strategies** (cached responses, alternative models)
10. **Track costs** to avoid unexpected bills
