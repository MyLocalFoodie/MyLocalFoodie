# Maestro Personas API

Persona endpoints for the Maestro assistant.

**Blueprint:** `maestro_personas_bp`  
**URL Prefix:** `/api/v1/feature/maestro/personas`

## Endpoints

- `GET /list`  
  Returns discovered personas from `app/api/v1/chatbot/references/personas/`.  
  ```json
  { "personas": [ { "id": "maestro", "label": "Maestro" }, ... ] }
