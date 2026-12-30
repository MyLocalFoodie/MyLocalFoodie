"""Share orchestration while preserving the feature's Responses API adapter."""
from functools import partial

from app.api.v1.chatbot import multi_agent_orchestrator as shared
from app.api.v1.chatbot.multi_agent_orchestrator import (
    AgentExecution, AgentPriorityManager, AgentTask, IndustryContextAnalyzer,
    OrchestrationResult, PersonaAgentMapper, PersonaDefinition, PersonaLoader,
    TaskIntentAnalyzer, __all__,
)
from . import responses


class MultiAgentOrchestrator(shared.MultiAgentOrchestrator):
    provider = responses


create_orchestrator = partial(
    shared.create_orchestrator, orchestrator_class=MultiAgentOrchestrator
)
orchestrate_multi_agent_response = partial(
    shared.orchestrate_multi_agent_response, orchestrator_class=MultiAgentOrchestrator
)
