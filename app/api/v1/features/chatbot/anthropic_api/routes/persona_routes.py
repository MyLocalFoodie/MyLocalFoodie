"""Persona Routes - List and retrieve personas"""
import logging
from flask import Blueprint, jsonify

from ..services.persona_service import PersonaService, PersonaNotFoundError
from ..system.constants import PERSONAS_DIR

logger = logging.getLogger(__name__)

# Initialize persona service
persona_service = PersonaService(persona_directory=PERSONAS_DIR)

persona_bp = Blueprint('personas', __name__, url_prefix='/api/v1/chat')


@persona_bp.route('/personas', methods=['GET'])
def list_personas():
    """
    List all available personas.

    Returns:
        200: List of available personas with metadata
        500: Internal server error
    """
    try:
        # Load all personas
        personas = persona_service.load_all_personas()

        # Filter to only enabled personas for the response
        enabled_personas = [p for p in personas if p.get('enabled', True)]

        return jsonify({
            "personas": enabled_personas,
            "count": len(enabled_personas)
        }), 200

    except Exception as e:
        logger.error(f"Error listing personas: {e}")
        return jsonify({"error": "Internal server error"}), 500


@persona_bp.route('/personas/<persona_id>', methods=['GET'])
def get_persona(persona_id):
    """
    Get persona details.

    Returns:
        200: Persona details (without full system prompt for security)
        404: Persona not found
        500: Internal server error
    """
    try:
        # Get persona data
        persona_data = persona_service.get_persona(persona_id)

        # Return limited fields (exclude system_prompt for security)
        response = {
            "id": persona_data.get('id'),
            "name": persona_data.get('display_name', persona_data.get('id')),
            "description": persona_data.get('description', ''),
            "enabled": persona_data.get('enabled', True),
            "has_knowledge_base": bool(
                persona_data.get('tools', {}).get('file_search', {}).get('vector_store_id')
            )
        }

        return jsonify(response), 200

    except PersonaNotFoundError as e:
        logger.warning(f"Persona not found: {e}")
        return jsonify({"error": str(e)}), 404

    except Exception as e:
        logger.error(f"Error getting persona: {e}")
        return jsonify({"error": "Internal server error"}), 500
