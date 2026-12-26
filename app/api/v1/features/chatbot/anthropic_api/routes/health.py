"""Health Check Route - Service health monitoring"""
import logging
from flask import Blueprint, jsonify
from mongoengine import connect
from mongoengine.connection import get_db

from ..services.bedrock_service import BedrockService
from ..services.persona_service import PersonaService
from ..system.constants import PERSONAS_DIR

logger = logging.getLogger(__name__)

# Lazy-initialize services (defer until first request to avoid import-time failures)
bedrock_service = None
persona_service = None


def _get_bedrock_service():
    global bedrock_service
    if bedrock_service is None:
        bedrock_service = BedrockService()
    return bedrock_service


def _get_persona_service():
    global persona_service
    if persona_service is None:
        persona_service = PersonaService(persona_directory=PERSONAS_DIR)
    return persona_service

health_bp = Blueprint('health', __name__, url_prefix='/api/v1/chat')


@health_bp.route('/health', methods=['GET'])
def health_check():
    """
    Check service health including Bedrock connectivity and MongoDB.

    Returns:
        200: Health check results with component status
    """
    health_status = {
        "service": "Maestro AI Chat",
        "status": "unknown",
        "components": {}
    }

    # Check MongoDB connectivity
    try:
        db = get_db()
        # Ping MongoDB
        db.command('ping')
        health_status["components"]["mongodb"] = {
            "status": "healthy",
            "database": db.name
        }
    except Exception as e:
        logger.error(f"MongoDB health check failed: {e}")
        health_status["components"]["mongodb"] = {
            "status": "unhealthy",
            "error": str(e)
        }

    # Check Bedrock connectivity
    try:
        bedrock_status = _get_bedrock_service().health_check()
        health_status["components"]["bedrock"] = bedrock_status
    except Exception as e:
        logger.error(f"Bedrock health check failed: {e}")
        health_status["components"]["bedrock"] = {
            "status": "unhealthy",
            "error": str(e)
        }

    # Check personas loaded
    try:
        personas = _get_persona_service().load_all_personas()
        health_status["components"]["personas"] = {
            "status": "healthy",
            "count": len(personas),
            "enabled_count": len([p for p in personas if p.get('enabled', True)])
        }
    except Exception as e:
        logger.error(f"Persona health check failed: {e}")
        health_status["components"]["personas"] = {
            "status": "unhealthy",
            "error": str(e)
        }

    # Overall health status
    all_healthy = all(
        component.get('status') == 'healthy' or component.get('healthy') is True
        for component in health_status["components"].values()
    )

    health_status["status"] = "healthy" if all_healthy else "degraded"

    # Return 200 even if degraded (allows monitoring systems to see details)
    return jsonify(health_status), 200
