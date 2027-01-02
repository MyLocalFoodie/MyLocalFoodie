# Configuration reference

Production uses the process environment. The development runner can load a local .env without replacing existing variables. A change requires restarting the process. This inventory covers literal Python environment lookups. Provider SDKs may also read credentials through their own configuration.

Setting | Requirement | Example consumer
--- | --- | ---
`ALLOW_TOKEN_QUERY_PARAM` | Optional override | `app/utils/auth/decorators.py`
`ANTHROPIC_API_KEY` | Feature-specific | `app/services/recipe_generator/recipe_generator_services.py`
`AWS_ACCESS_KEY_ID` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`AWS_REGION` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`AWS_SECRET_ACCESS_KEY` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`BEDROCK_KB_ID` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`BEDROCK_MAX_TOKENS` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`BEDROCK_MODEL_ID` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`BEDROCK_TEMPERATURE` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`CHATBOT_MAX_HISTORY` | Optional override | `app/api/v1/features/chatbot/openai_api/responses_secure.py`
`CHATBOT_REDACT_PII` | Optional override | `app/api/v1/features/chatbot/openai_api/responses_secure.py`
`CHATBOT_SANITIZE_OUTPUT` | Optional override | `app/api/v1/features/chatbot/openai_api/responses_secure.py`
`CHATBOT_SERVER` | Optional override | `app/api/v1/chatbot/core/chatbot.py`
`CHATKIT_API_BASE` | Feature-specific | `app/api/v1/chatbot/chatkit/bp.py`
`CHATKIT_CHEF_WORKFLOW_ID` | Feature-specific | `app/api/v1/chatbot/chatkit/bp.py`
`CHATKIT_DEFAULT_WORKFLOW_ID` | Feature-specific | `app/api/v1/chatbot/chatkit/bp.py`
`CHATKIT_HR_MANAGER_WORKFLOW_ID` | Feature-specific | `app/api/v1/chatbot/chatkit/bp.py`
`CHATKIT_HR_PRO_WORKFLOW_ID` | Feature-specific | `app/api/v1/chatbot/chatkit/bp.py`
`CHATKIT_MAESTRO_WORKFLOW_ID` | Feature-specific | `app/api/v1/chatbot/chatkit/bp.py`
`CHATKIT_NUTRITIONIST_WORKFLOW_ID` | Feature-specific | `app/api/v1/chatbot/chatkit/bp.py`
`CORS_ORIGINS` | Optional override | `app/config/base_config.py`
`CSP_ADD_STRICT_DYNAMIC` | Optional override | `app/utils/security/csp_utils.py`
`CSP_ALLOW_DATA_IMG` | Optional override | `app/utils/security/csp_utils.py`
`CSP_ALLOW_EVAL` | Optional override | `app/utils/security/csp_utils.py`
`CSP_ALLOW_UNSAFE_INLINE_STYLE` | Optional override | `app/utils/security/csp_utils.py`
`CSP_ENABLED` | Optional override | `app/utils/security/csp_utils.py`
`CSP_EXTRA_CONNECT_SRC` | Optional override | `app/utils/security/csp_utils.py`
`CSP_EXTRA_FONT_SRC` | Optional override | `app/utils/security/csp_utils.py`
`CSP_EXTRA_FRAME_SRC` | Optional override | `app/utils/security/csp_utils.py`
`CSP_EXTRA_IMG_SRC` | Optional override | `app/utils/security/csp_utils.py`
`CSP_EXTRA_SCRIPT_SRC` | Optional override | `app/utils/security/csp_utils.py`
`CSP_EXTRA_STYLE_SRC` | Optional override | `app/utils/security/csp_utils.py`
`CSP_INCLUDE_HTTPS` | Optional override | `app/utils/security/csp_utils.py`
`CSP_MODE` | Optional override | `app/utils/security/csp_utils.py`
`CSP_REPORT_URI` | Optional override | `app/utils/security/csp_utils.py`
`DISABLE_USERS_MODEL_AUTOREGISTER` | Optional override | `app/models/users/__init__.py`
`EMBEDDING_DIMENSIONS` | Optional override | `app/api/v1/chatbot/services/ingestion/maestro_ingest.py`
`EMPLOYMENT_ROLES_JSON` | Optional override | `app/scripts/roles/import_employment_roles.py`
`ENABLE_INDEX_CHECK` | Optional override | `app/models/business_entities/companies_models.py`
`FEATURE_MONGO` | Optional override | `app/config/base_config.py`
`FLASK_DEBUG` | Optional override | `app/api/v1/chatbot/core/chatbot.py`
`FLASK_ENV` | Set by ci/start.sh in production | `app/__init__.py`
`FLASK_HOST` | Optional override | `run.py`
`FLASK_PORT` | Optional override | `run.py`
`FLASK_RUN_HOST` | Optional override | `app/api/v1/chatbot/core/chatbot.py`
`FLASK_RUN_PORT` | Optional override | `app/api/v1/chatbot/core/chatbot.py`
`FLASK_SKIP_DOTENV` | Optional override | `run.py`
`GOOGLE_CLIENT_ID` | Feature-specific | `app/utils/google_utils.py`
`GUNICORN_ACCESS_LOG` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`GUNICORN_BIND` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`GUNICORN_CHDIR` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`GUNICORN_ERROR_LOG` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`GUNICORN_LOG_LEVEL` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`GUNICORN_PID` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`GUNICORN_RELOAD` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`GUNICORN_THREADS` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`GUNICORN_WORKERS` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`GUNICORN_WORKER_CLASS` | Optional override | `app/config/gunicorn/gunicorn_config.py`
`JWT_SECRET_KEY` | Optional override | `app/__init__.py`
`LANGCACHE_API` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`LANGCACHE_CACHE_ID` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`LANGCACHE_TIMEOUT` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`LANGCAHE_CACHE_ID` | Optional override | `app/config/redis_langcache/redis_langcache_config.py`
`LOG_LEVEL` | Optional override | `app/api/v1/chatbot/services/ingestion/voyage_ingest.py`
`MAESTRO_DB_NAME` | Feature-specific | `app/api/v1/chatbot/services/ingestion/maestro_ingest.py`
`MAESTRO_DEFAULT_PROVIDER` | Feature-specific | `app/api/v1/features/chatbot/providers/factory.py`
`MAESTRO_EMBEDDING_DIMENSIONS` | Feature-specific | `app/extensions/maestro_vector.py`
`MAESTRO_EMBEDDING_MODEL` | Feature-specific | `app/extensions/maestro_vector.py`
`MAESTRO_EMBED_COLLECTION` | Feature-specific | `app/api/v1/chatbot/services/ingestion/maestro_ingest.py`
`MAESTRO_EMBED_PROVIDER` | Feature-specific | `app/api/v1/chatbot/services/maestro/maestro_agent.py`
`MAESTRO_MAX_HISTORY` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`MAESTRO_MAX_MESSAGE_LENGTH` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`MAESTRO_OPENAI_API_KEY` | Feature-specific | `app/utils/chatbot/maestro/maestro_openai_helper_utils.py`
`MAESTRO_OPENAI_BASE_URL` | Feature-specific | `app/utils/chatbot/maestro/maestro_openai_helper_utils.py`
`MAESTRO_OPENAI_DEFAULT_MODEL` | Feature-specific | `app/utils/chatbot/maestro/maestro_openai_helper_utils.py`
`MAESTRO_RATE_LIMIT_CONVERSATIONS` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`MAESTRO_RATE_LIMIT_MESSAGES` | Feature-specific | `app/api/v1/features/chatbot/anthropic_api/system/config.py`
`MAESTRO_VECTOR_DB` | Feature-specific | `app/extensions/maestro_vector.py`
`MAESTRO_VECTOR_INDEX_NAME` | Feature-specific | `app/extensions/maestro_vector.py`
`MONGODB_DBNAME` | Required in production | `app/api/v1/chatbot/services/ingestion/maestro_ingest.py`
`MONGODB_MAX_POOL_SIZE` | Optional override | `app/config/base_config.py`
`MONGODB_MIN_POOL_SIZE` | Optional override | `app/config/base_config.py`
`MONGODB_SERVER_SELECTION_TIMEOUT_MS` | Optional override | `app/config/base_config.py`
`MONGODB_URI` | Required in production | `app/api/v1/chatbot/services/ingestion/maestro_ingest.py`
`MONGO_DBNAME` | Legacy alias for MONGODB_DBNAME | `app/api/v1/chatbot/services/ingestion/maestro_ingest.py`
`OPENAI_API_KEY` | Feature-specific | `app/api/v1/chatbot/chatkit/bp.py`
`OPENAI_API_KEY_FILE` | Feature-specific | `app/config/chatbot/__init__.py`
`OPENAI_BASE_URL` | Feature-specific | `app/utils/chatbot/maestro/maestro_openai_helper_utils.py`
`OPENAI_DEFAULT_MODEL` | Feature-specific | `app/utils/chatbot/maestro/maestro_openai_helper_utils.py`
`OPENAI_EMBEDDING_MODEL` | Feature-specific | `app/api/v1/chatbot/services/ingestion/maestro_ingest.py`
`OPENAI_MODEL` | Feature-specific | `app/api/v1/chatbot/responses.py`
`PASSWORD_POLICY_MIN_LENGTH` | Optional override | `app/utils/security/passwordManager_utils.py`
`PASSWORD_POLICY_REQUIRE_DIGIT` | Optional override | `app/utils/security/passwordManager_utils.py`
`PASSWORD_POLICY_REQUIRE_LOWER` | Optional override | `app/utils/security/passwordManager_utils.py`
`PASSWORD_POLICY_REQUIRE_SPECIAL` | Optional override | `app/utils/security/passwordManager_utils.py`
`PASSWORD_POLICY_REQUIRE_UPPER` | Optional override | `app/utils/security/passwordManager_utils.py`
`PASSWORD_POLICY_SPECIAL_CHARS` | Optional override | `app/utils/security/passwordManager_utils.py`
`PASSWORD_ROTATION_DAYS` | Optional override | `app/utils/security/passwordManager_utils.py`
`PORT` | Optional override | `run.py`
`R2_ACCESS_KEY_ID` | Feature-specific | `app/services/photos/photos_services.py`
`R2_BUCKET` | Feature-specific | `app/services/photos/photos_services.py`
`R2_ENDPOINT_URL` | Feature-specific | `app/services/photos/photos_services.py`
`R2_SECRET_ACCESS_KEY` | Feature-specific | `app/services/photos/photos_services.py`
`RECIPE_GENERATOR_ANTHROPIC_MODEL` | Optional override | `app/services/recipe_generator/recipe_generator_services.py`
`RECIPE_GENERATOR_OPENAI_MODEL` | Optional override | `app/services/recipe_generator/recipe_generator_services.py`
`REDIS_CONNECT_TIMEOUT` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`REDIS_DB` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`REDIS_HOST` | Feature-specific | `app/__init__.py`
`REDIS_MAX_CONNECTIONS` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`REDIS_PASSWORD` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`REDIS_PORT` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`REDIS_SOCKET_TIMEOUT` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`REDIS_SSL` | Feature-specific | `app/config/redis_langcache/redis_langcache_config.py`
`REDIS_URL` | Feature-specific | `app/config/base_config.py`
`SECRET_KEY` | Required in production | `app/__init__.py`
`SERVICE_NAME` | Optional override | `app/config/redis_langcache/redis_langcache_config.py`
`SQUARE_APPLICATION_ID` | Feature-specific | `app/services/takings/square.py`
`SQUARE_APPLICATION_SECRET` | Feature-specific | `app/services/takings/square.py`
`SQUARE_ENVIRONMENT` | Optional override | `app/services/takings/square.py`
`STRICT_IMPORT_VERIFY` | Optional override | `run.py`
`TILL_TOKEN_KEY` | Feature-specific | `app/services/takings/tills.py`
`VERIFY_IMPORTS` | Optional override | `run.py`
`VOYAGE_API_KEY` | Feature-specific | `app/api/v1/chatbot/services/ingestion/voyage_ingest.py`
`VOYAGE_COLLECTION` | Feature-specific | `app/api/v1/chatbot/services/retrieval/voyage_search.py`
`VOYAGE_EMBEDDINGS_COLLECTION` | Feature-specific | `app/api/v1/chatbot/services/ingestion/voyage_ingest.py`
`VOYAGE_EMBEDDING_MODEL` | Feature-specific | `app/api/v1/chatbot/services/ingestion/voyage_ingest.py`
`VOYAGE_INGEST_LOG_LEVEL` | Feature-specific | `app/api/v1/chatbot/services/ingestion/voyage_ingest.py`
`VOYAGE_MODEL` | Feature-specific | `app/api/v1/chatbot/services/maestro/maestro_agent.py`
`VOYAGE_USE_BSON` | Feature-specific | `app/api/v1/chatbot/services/ingestion/voyage_ingest.py`
`VOYAGE_VECTOR_DIM` | Feature-specific | `app/api/v1/chatbot/services/ingestion/voyage_ingest.py`
`VOYAGE_VECTOR_INDEX_NAME` | Feature-specific | `app/api/v1/chatbot/services/retrieval/voyage_search.py`
