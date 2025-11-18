# Maestro Chatbot · Utilities Package

Production-ready utilities used by the **Maestro** chatbot feature.  
Every module in this directory:

- Lives under `app/utils/chatbot/maestro/`
- Follows the required `*_utils.py` naming pattern
- Is **auto-discovered** by `app.registries.utils.utils_registry`
- Exposes:
  - `UTIL_NAMESPACE`
  - `UTIL_EXPORTS`
  - optional `init_utils(app, registry)`
- Avoids heavy side-effects at import time
- Supports app-scoped singletons via `app.extensions[...]`

---

## Directory Structure

```text
app/utils/chatbot/maestro/
├── __init__.py
├── maestro_openai_helper_utils.py
├── maestro_openai_wrapper_utils.py
├── maestro_enhanced_cache_utils.py
├── maestro_guardrails_utils.py
├── maestro_performance_monitor_utils.py
├── maestro_security_utils.py
└── README.md
```

---

## Module Summary

### 1. OpenAI Helper

**File:** `maestro_openai_helper_utils.py`  
**Namespace:** `chatbot.maestro.openai`  

Exports:

- `OpenAIHelper`
- `get_openai_helper(app)`

Features:

- Unified interface for `openai` v1+ and legacy clients.
- Reads API configuration from:
  - `MAESTRO_OPENAI_*`
  - or fallback `OPENAI_*`
- Provides:
  - `chat(messages, **kwargs)`
  - `chat_stream(messages, **kwargs)`
- App-scoped singleton stored under:
  - `app.extensions["maestro_openai_helper"]`

---

### 2. OpenAI Wrapper / Compatibility Layer

**File:** `maestro_openai_wrapper_utils.py`  
**Namespace:** `chatbot.maestro.openai`

Exports:

- `complete_chat(prompt_dict)`
- `complete_chat_stream(prompt_dict)`

Features:

- Bridges older persona modules that expect:

  ```json
  { "system": "...", "user": "..." }
  ```

- Delegates to `OpenAIHelper`
- Standardises return format:

  - `"text"`
  - `"usage"`
  - `"error"`

---

### 3. Enhanced Cache

**File:** `maestro_enhanced_cache_utils.py`  
**Namespace:** `chatbot.maestro.cache`

Exports:

- `CacheItem`
- `EnhancedCache`
- `get_maestro_cache(app)`

Features:

- TTL cache with:
  - Memory limits
  - Size limits
  - LRU-style eviction
  - Eviction history
  - Statistics
- App-scoped singleton:
  - `app.extensions["maestro_cache"]`

Config keys:

```python
MAESTRO_CACHE_MAX_SIZE
MAESTRO_CACHE_MAX_MEM
MAESTRO_CACHE_TTL
```

---

### 4. Guardrails / JD Validation

**File:** `maestro_guardrails_utils.py`  
**Namespace:** `chatbot.maestro.guardrails`

Exports:

- `validate_jd_structure`
- `assert_jd_has_sections`
- `check_for_questionnaire_pattern`
- `JobDescriptionValidationError`

Features:

- Ensures HR job descriptions:
  - Are not questionnaires
  - Have required sections
  - Avoid placeholder-spam
  - Meet minimum length requirements

Used heavily by personas like **hr-pro**.

---

### 5. Performance Monitor

**File:** `maestro_performance_monitor_utils.py`  
**Namespace:** `chatbot.maestro.perf`

Exports:

- `PerfMonitor`
- `MetricWindow`
- `utils_init(app)` → attaches perf monitor to app

Features:

- Timing context manager
- Timing decorator
- Rolling window of execution times
- Optional psutil metrics (degrades gracefully)
- App-scoped location:
  - `app.extensions["maestro"]["perf_monitor"]`

---

### 6. Security Utilities

**File:** `maestro_security_utils.py`  
**Namespace:** `chatbot.maestro.sec`

Exports:

- `ValidationError`
- `SecurityUtils`
- `get_security_utils(app)`

Features:

- Highly tuned detection for:
  - SQL injection
  - XSS
  - Path traversal
  - Shell-style command injection
  - File inclusion signatures
- Sanitization helpers
- Track / store last N security events

Config:

```python
MAESTRO_SECURITY_MAX_EVENTS
```

---

## Registry Integration

The `utils_registry` imports every module ending in `_utils.py` and reads:

- `UTIL_NAMESPACE` → e.g. `"chatbot.maestro.openai"`
- `UTIL_EXPORTS` → dict of objects/functions/classes
- `init_utils(app, registry)` → optional warm-up step

Typical keys exposed:

```text
chatbot.maestro.openai.OpenAIHelper
chatbot.maestro.openai.complete_chat
chatbot.maestro.cache.EnhancedCache
chatbot.maestro.cache.get_maestro_cache
chatbot.maestro.guardrails.validate_jd_structure
chatbot.maestro.perf.PerfMonitor
chatbot.maestro.sec.SecurityUtils
```

---

## Flask Integration (Recommended)

```python
from flask import current_app
from app.utils.chatbot.maestro import (
    get_openai_helper,
    get_maestro_cache,
    get_security_utils,
    get_perf_monitor,
)

helper = get_openai_helper(current_app)
cache = get_maestro_cache(current_app)
sec   = get_security_utils(current_app)
perf  = get_perf_monitor(current_app)
```

All helpers:

- Return app-scoped singletons
- Fallback to standalone instances in tests / scripts

---

## Testing Notes

- Absolutely **no side effects** on import.
- All modules can operate standalone for unit tests.
- Registries may load them in any order — everything is resilient.

---

**Tip:** Always import utilities through the package namespace:

```python
from app.utils.chatbot.maestro import get_openai_helper
```

This keeps external references stable even if internal module names change later.
