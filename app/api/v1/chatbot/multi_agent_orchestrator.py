# app/api/v1/chatbot/multi_agent_orchestrator.py
# -*- coding: utf-8 -*-
"""
Multi-Agent Orchestration System - Enhanced Hybrid Version

Combines:
- Industry context detection and quality control from production system
- Structured persona loading and error handling from new system
- Priority-based token allocation
- Quality review integration
- Parallel execution with efficient token budgets
"""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
from logging import getLogger

from . import responses

log = getLogger(__name__)


# ============================================================================
# INDUSTRY CONTEXT ANALYZER (from production system)
# ============================================================================

class IndustryContextAnalyzer:
    """
    Analyzes prompts to detect industry-specific requirements and inject appropriate context.
    CRITICAL for fine dining and executive roles - maintains professional standards.
    """
    
    INDUSTRY_CONTEXTS = {
        'fine_dining': {
            'keywords': [
                r'\bfine\s+dining\b', 
                r'\bmichelin\b', 
                r'\bhaut[e]?\s+cuisine\b', 
                r'\bgourmet\b',
                r'\bexecutive\s+chef\b', 
                r'\bhead\s+chef\b.*\b(fine|upscale|luxury)'
            ],
            'context': """
=== CRITICAL INDUSTRY CONTEXT: Fine Dining ===
- Use sophisticated, professional language ONLY
- STRICTLY NO emojis, NO casual phrases, NO clickbait, NO exclamation marks in titles
- Refer to "guests" or "diners", NEVER "customers"
- Emphasize Michelin standards, culinary technique mastery, regional authenticity
- Executive roles (Head Chef, Executive Chef) require 8-10+ years minimum experience
- MUST include: brigade system knowledge, tasting menu experience, seasonal sourcing, advanced techniques
- Salary ranges and comprehensive packages ESSENTIAL for executive roles
- Restaurant prestige, awards, and culinary reputation MUST be highlighted
- Use industry vocabulary: mise en place, brigade de cuisine, amuse-bouche, degustation, plating technique
- NO generic words: delicious, yummy, tasty → USE: exquisite, refined, meticulously crafted
=== END FINE DINING CONTEXT ===
""",
        },
        'executive_role': {
            'keywords': [
                r'\b(head\s+chef|executive\s+chef|chief|director|ceo|cfo|cto|coo|vp|vice\s+president|president|managing\s+director)\b'
            ],
            'context': """
=== CRITICAL ROLE LEVEL: Executive/Senior Leadership ===
- Professional, formal tone REQUIRED - NO casual language
- STRICTLY NO generic recruitment clichés ("Exciting Opportunity!", "We'd love to hear from you!")
- Comprehensive compensation packages and benefits REQUIRED
- Emphasize strategic responsibilities, P&L ownership, leadership scope
- Minimum experience: 8-10+ years for Head Chef, 10-15+ years for C-level
- MUST include: reporting structure, team size, budget responsibility, strategic impact
- Use sophisticated vocabulary matching executive level
- Focus on business outcomes, not just task execution
=== END EXECUTIVE ROLE CONTEXT ===
""",
        },
        'hospitality': {
            'keywords': [
                r'\b(restaurant|hotel|hospitality|culinary|chef|sommelier)\b'
            ],
            'context': """
=== INDUSTRY CONTEXT: Hospitality/Culinary ===
- Use hospitality industry-specific terminology
- Focus on guest experience and service excellence standards
- Include licensing and certification requirements where applicable
- Specify shift patterns, service periods, and operational hours
- Emphasize team dynamics and organizational structures (brigade, front of house, etc.)
- Mention awards, ratings, industry recognition (Michelin, Chef's Hat, AAA, etc.)
=== END HOSPITALITY CONTEXT ===
""",
        },
    }
    
    @classmethod
    def detect_context(cls, prompt: str) -> str:
        """Detect and build comprehensive industry context."""
        contexts = []
        prompt_lower = prompt.lower()
        
        for context_name, config in cls.INDUSTRY_CONTEXTS.items():
            if any(re.search(pattern, prompt_lower) for pattern in config['keywords']):
                contexts.append(config['context'])
        
        if contexts:
            return "\n".join(contexts) + "\n"
        return ""
    
    @classmethod
    def get_context_types(cls, prompt: str) -> Dict[str, bool]:
        """Get which context types are active."""
        prompt_lower = prompt.lower()
        return {
            context_name: any(re.search(pattern, prompt_lower) for pattern in config['keywords'])
            for context_name, config in cls.INDUSTRY_CONTEXTS.items()
        }


# ============================================================================
# AGENT PRIORITY MANAGER (from production system)
# ============================================================================

class AgentPriorityManager:
    """
    Manages agent priorities and token allocation based on role level and industry.
    Ensures quality-reviewer and critical agents get appropriate resources.
    """
    
    PRIORITY_RULES = {
        'executive_role': {
            'hr-pro': 10,
            'docs-architect': 9,
            'legal-advisor': 8,
            'doc-generate': 7,
            'business-analyst': 7,
            'content-marketer': 3,
            'search-specialist': 2,
            'quality-reviewer': 10,
        },
        'fine_dining': {
            'hr-pro': 10,
            'docs-architect': 8,
            'doc-generate': 7,
            'legal-advisor': 7,
            'business-analyst': 6,
            'content-marketer': 2,
            'search-specialist': 1,
            'quality-reviewer': 10,
        },
        'hospitality': {
            'hr-pro': 9,
            'docs-architect': 7,
            'doc-generate': 7,
            'content-marketer': 5,
            'quality-reviewer': 9,
        },
    }
    
    @classmethod
    def get_priority(cls, agent_name: str, context: Dict[str, bool]) -> Tuple[int, float]:
        """Get priority and weight for agent based on context."""
        priority = 5
        weight = 1.0
        
        for context_type, is_active in context.items():
            if is_active and context_type in cls.PRIORITY_RULES:
                agent_priority = cls.PRIORITY_RULES[context_type].get(agent_name, 5)
                if agent_priority > priority:
                    priority = agent_priority
        
        weight = priority / 10.0
        return priority, weight
    
    @classmethod
    def allocate_tokens(cls, agents: List[str], context: Dict[str, bool], total_budget: int) -> Dict[str, int]:
        """Allocate tokens based on priority weights."""
        priorities = {agent: cls.get_priority(agent, context) for agent in agents}
        total_weight = sum(weight for _, weight in priorities.values())
        
        allocations = {}
        for agent, (priority, weight) in priorities.items():
            # Ensure minimum token allocation, higher for quality-reviewer
            min_tokens = 2048 if agent == 'quality-reviewer' else 512
            allocations[agent] = max(min_tokens, int((total_budget * weight) / total_weight))
        
        return allocations


# ============================================================================
# TASK INTENT ANALYZER (from production system)
# ============================================================================

class TaskIntentAnalyzer:
    """Analyzes user prompts to determine which agents are needed."""
    
    INTENT_PATTERNS = {
        'document_generation': [
            r'\b(create|generate|produce|draft|write)\b.*\b(document|doc|report|template|form|policy|procedure)\b',
            r'\b(job\s+(?:description|vacancy|advertisement|ad|posting))\b',
            r'\b(employment|employee)\s+(?:contract|agreement|handbook)\b',
            r'\b(disciplinary|warning|termination)\s+(?:letter|template|notice)\b',
        ],
        'legal_content': [
            r'\b(legal|compliance|regulatory|contractual|agreement|terms|policy)\b',
            r'\b(employment\s+contract|disciplinary\s+(?:action|template)|termination)\b',
            r'\b(privacy|data\s+protection|gdpr|ccpa)\b',
        ],
        'marketing_content': [
            r'\b(marketing|advertisement|ad|promotion|vacancy\s+ad|job\s+ad)\b',
            r'\b(content|copy|messaging|campaign)\b',
        ],
        'technical_docs': [
            r'\b(technical|architecture|system|api|documentation)\b',
            r'\b(handbook|manual|guide|reference)\b',
        ],
        'business_analysis': [
            r'\b(analyze|analysis|metrics|kpi|performance|roi)\b',
            r'\b(business\s+case|feasibility|cost-benefit)\b',
        ],
    }
    
    @classmethod
    def analyze(cls, prompt: str) -> Dict[str, bool]:
        """Analyze prompt to determine which agent categories are needed."""
        prompt_lower = prompt.lower()
        intents = {}
        
        for intent, patterns in cls.INTENT_PATTERNS.items():
            intents[intent] = any(re.search(pattern, prompt_lower) for pattern in patterns)
        
        return intents


# ============================================================================
# PERSONA AGENT MAPPER (from production system, enhanced)
# ============================================================================

class PersonaAgentMapper:
    """Maps personas and task intents to required agents/workflows."""
    
    PERSONA_AGENT_MAP = {
        'hr_perona': {
            'base': ['hr-pro'],
            'document_generation': ['docs-architect', 'doc-generate', 'content-marketer', 'quality-reviewer'],
            'legal_content': ['legal-advisor', 'docs-architect', 'doc-generate', 'quality-reviewer'],
            'marketing_content': ['content-marketer', 'search-specialist', 'quality-reviewer'],
            'business_analysis': ['business-analyst'],
        },
        'hr-pro': {  # Alias for hr_perona
            'base': ['hr-pro'],
            'document_generation': ['docs-architect', 'doc-generate', 'content-marketer', 'quality-reviewer'],
            'legal_content': ['legal-advisor', 'docs-architect', 'doc-generate', 'quality-reviewer'],
            'marketing_content': ['content-marketer', 'search-specialist', 'quality-reviewer'],
            'business_analysis': ['business-analyst'],
        },
        'default': {
            'document_generation': ['docs-architect', 'doc-generate'],
            'legal_content': ['legal-advisor'],
            'marketing_content': ['content-marketer'],
            'business_analysis': ['business-analyst'],
        },
    }
    
    @classmethod
    def get_agents(cls, persona: str, intents: Dict[str, bool]) -> List[str]:
        """Determine which agents are needed based on persona and intents."""
        persona_config = cls.PERSONA_AGENT_MAP.get(persona, cls.PERSONA_AGENT_MAP['default'])
        
        agents = set()
        
        # Add base agents
        if 'base' in persona_config:
            agents.update(persona_config['base'])
        
        # Add agents based on detected intents
        for intent, is_active in intents.items():
            if is_active and intent in persona_config:
                agents.update(persona_config[intent])
        
        return list(agents)


# ============================================================================
# PERSONA LOADER (from new system)
# ============================================================================

@dataclass
class PersonaDefinition:
    """Structured representation of a persona"""
    name: str
    title: str = ""
    description: str = ""
    model: str = "sonnet"
    content: str = ""
    file_path: Optional[Path] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class PersonaLoader:
    """Loads and manages persona definitions from markdown files with caching."""

    def __init__(self, personas_dir: Optional[Path] = None, system_dir: Optional[Path] = None):
        self.personas_dir = personas_dir
        self.system_dir = system_dir
        self._cache: Dict[str, PersonaDefinition] = {}
        self.base_paths = [p for p in [personas_dir, system_dir] if p and p.exists()]

    def _parse_frontmatter(self, content: str) -> tuple[Dict[str, Any], str]:
        """Extract YAML frontmatter and remaining content"""
        frontmatter_pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
        match = re.match(frontmatter_pattern, content, re.DOTALL)

        if not match:
            return {}, content

        yaml_content, markdown_content = match.groups()
        metadata = {}

        # Simple YAML parser
        for line in yaml_content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()

                # Handle lists
                if value.startswith('[') and value.endswith(']'):
                    value = [v.strip().strip('"\'') for v in value[1:-1].split(',')]
                # Handle booleans
                elif value.lower() in ('true', 'false'):
                    value = value.lower() == 'true'
                # Handle None/null
                elif value.lower() in ('null', 'none', ''):
                    value = None
                # Remove quotes from strings
                elif value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]

                metadata[key] = value

        return metadata, markdown_content.strip()

    def _find_agent_file(self, agent_name: str) -> Optional[Path]:
        """Find agent file in reference directories."""
        possible_filenames = [
            f"{agent_name}.md",
            f"{agent_name}-persona.md",
            f"{agent_name.replace('-', '_')}.md",
        ]
        
        for base_path in self.base_paths:
            if not base_path.exists():
                continue
            
            # Check direct path
            for filename in possible_filenames:
                agent_path = base_path / filename
                if agent_path.exists():
                    return agent_path
            
            # Check subdirectories
            for subdir in base_path.rglob('*'):
                if not subdir.is_dir():
                    continue
                for filename in possible_filenames:
                    agent_path = subdir / filename
                    if agent_path.exists():
                        return agent_path
        
        return None

    def load_persona(self, persona_id: str) -> Optional[PersonaDefinition]:
        """Load a persona by ID with caching"""
        # Check cache first
        if persona_id in self._cache:
            return self._cache[persona_id]

        # Find persona file
        file_path = self._find_agent_file(persona_id)
        if not file_path:
            log.warning(f"Persona file not found: {persona_id}")
            return None

        try:
            content = file_path.read_text(encoding='utf-8')
            metadata, markdown_content = self._parse_frontmatter(content)

            # Create persona definition
            persona = PersonaDefinition(
                name=metadata.get('name', persona_id),
                title=metadata.get('title', ''),
                description=metadata.get('description', ''),
                model=metadata.get('model', 'sonnet'),
                content=markdown_content,
                file_path=file_path,
                metadata=metadata
            )

            # Cache it
            self._cache[persona_id] = persona
            log.debug(f"Loaded persona: {persona_id} from {file_path}")
            return persona

        except Exception as e:
            log.error(f"Error loading persona {persona_id}: {e}")
            return None

    def clear_cache(self):
        """Clear the persona cache"""
        self._cache.clear()


# ============================================================================
# AGENT EXECUTION DATA STRUCTURES
# ============================================================================

@dataclass
class AgentTask:
    """Represents a task assigned to a specific agent."""
    agent_name: str
    persona_def: PersonaDefinition
    prompt: str
    priority: int = 5
    weight: float = 1.0
    max_tokens: int = 1024
    industry_context: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentExecution:
    """Result of a single agent execution"""
    agent_id: str
    response: responses.ChatResponse
    execution_time: float
    token_usage: int = 0
    success: bool = True
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OrchestrationResult:
    """Complete result of multi-agent orchestration"""
    primary_response: str
    agent_executions: List[AgentExecution] = field(default_factory=list)
    total_tokens: int = 0
    total_time: float = 0.0
    task_type: str = "general"
    synthesis_method: str = "single"
    metadata: Dict[str, Any] = field(default_factory=dict)


# ============================================================================
# MULTI-AGENT ORCHESTRATOR (Hybrid version)
# ============================================================================

class MultiAgentOrchestrator:
    """
    Orchestrates parallel execution of multiple agents with:
    - Industry context injection
    - Priority-based token allocation
    - Quality control review
    - Efficient token budgets
    """
    
    provider = responses

    def __init__(
        self,
        persona_loader: PersonaLoader,
        max_workers: int = 4,
        token_budget: int = 150000,
        enable_parallel: bool = True
    ):
        self.persona_loader = persona_loader
        self.max_workers = max_workers
        self.token_budget = token_budget
        self.enable_parallel = enable_parallel

    def orchestrate(
        self,
        user_message: str,
        persona: str = "default",
        history: Optional[List[Dict[str, Any]]] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        **kwargs
    ) -> OrchestrationResult:
        """
        Main orchestration method combining both systems:
        1. Detect industry context and intents
        2. Determine required agents with priorities
        3. Execute agents with context injection
        4. Apply quality review
        5. Synthesize results
        """
        start_time = time.perf_counter()
        
        # Step 1: Analyze task and context
        intents = TaskIntentAnalyzer.analyze(user_message)
        context_types = IndustryContextAnalyzer.get_context_types(user_message)
        industry_context = IndustryContextAnalyzer.detect_context(user_message)
        
        log.info(f"Detected intents: {[k for k, v in intents.items() if v]}")
        log.info(f"Detected contexts: {[k for k, v in context_types.items() if v]}")
        
        # Step 2: Determine required agents
        agent_names = PersonaAgentMapper.get_agents(persona, intents)
        
        if not agent_names:
            # Fallback to single agent
            return self._execute_single_agent(
                user_message,
                persona,
                history,
                model,
                temperature,
                start_time
            )
        
        log.info(f"Selected agents: {agent_names}")
        
        # Step 3: Load personas and create tasks
        token_allocations = AgentPriorityManager.allocate_tokens(
            agent_names, 
            context_types, 
            self.token_budget
        )
        
        tasks = []
        for agent_name in agent_names:
            persona_def = self.persona_loader.load_persona(agent_name)
            if not persona_def:
                log.warning(f"Could not load persona: {agent_name}")
                continue
            
            priority, weight = AgentPriorityManager.get_priority(agent_name, context_types)
            
            task = AgentTask(
                agent_name=agent_name,
                persona_def=persona_def,
                prompt=user_message,
                priority=priority,
                weight=weight,
                max_tokens=token_allocations.get(agent_name, 1024),
                industry_context=industry_context,
                metadata={'intents': intents, 'context_types': context_types}
            )
            tasks.append(task)
        
        if not tasks:
            return self._execute_single_agent(
                user_message,
                persona,
                history,
                model,
                temperature,
                start_time
            )
        
        # Step 4: Execute with quality review
        executions = self._execute_with_quality_review(
            tasks,
            history,
            model,
            temperature
        )
        
        # Step 5: Synthesize results
        synthesized_response = self._synthesize_responses(
            executions,
            persona,
            context_types
        )
        
        total_time = time.perf_counter() - start_time
        total_tokens = sum(e.token_usage for e in executions)
        
        return OrchestrationResult(
            primary_response=synthesized_response,
            agent_executions=executions,
            total_tokens=total_tokens,
            total_time=total_time,
            task_type="multi_agent",
            synthesis_method="quality_reviewed",
            metadata={
                'intents': intents,
                'context_types': context_types,
                'agents_used': [e.agent_id for e in executions],
                'successful_agents': [e.agent_id for e in executions if e.success]
            }
        )

    def _execute_single_agent(
        self,
        user_message: str,
        persona_id: str,
        history: Optional[List[Dict[str, Any]]],
        model: Optional[str],
        temperature: Optional[float],
        start_time: float
    ) -> OrchestrationResult:
        """Execute a single agent without multi-agent orchestration"""
        persona_def = self.persona_loader.load_persona(persona_id)
        system_prompt = persona_def.content if persona_def else ""
        
        # Add industry context even for single agent
        industry_context = IndustryContextAnalyzer.detect_context(user_message)
        if industry_context:
            system_prompt = industry_context + "\n" + system_prompt

        # Build messages
        messages = []
        if history:
            for msg in history[-3:]:
                messages.append(self.provider.ChatMessage(
                    role=msg.get('role', 'user'),
                    content=msg.get('content', '')
                ))
        messages.append(self.provider.ChatMessage(role='user', content=user_message))

        # Execute
        response = self.provider.generate_response(
            messages=messages,
            system_prompt=system_prompt,
            model=model or (persona_def.model if persona_def else None),
            temperature=temperature if temperature is not None else 0.2
        )

        execution_time = time.perf_counter() - start_time
        
        execution = AgentExecution(
            agent_id=persona_id,
            response=response,
            execution_time=execution_time,
            token_usage=response.usage_tokens_total or 0,
            success=response.finish_reason != 'error'
        )

        return OrchestrationResult(
            primary_response=response.text,
            agent_executions=[execution],
            total_tokens=response.usage_tokens_total or 0,
            total_time=execution_time,
            task_type="single_agent",
            synthesis_method="single"
        )

    def _execute_agent(
        self,
        task: AgentTask,
        history: Optional[List[Dict[str, Any]]],
        model: Optional[str],
        temperature: Optional[float]
    ) -> AgentExecution:
        """Execute a single agent task with industry context injection"""
        start_time = time.perf_counter()
        
        try:
            # Build system prompt with industry context
            system_prompt = task.industry_context + task.persona_def.content

            # Build messages
            messages = []
            if history:
                for msg in history[-3:]:
                    messages.append(self.provider.ChatMessage(
                        role=msg.get('role', 'user'),
                        content=msg.get('content', '')
                    ))
            messages.append(self.provider.ChatMessage(role='user', content=task.prompt))

            # Execute
            response = self.provider.generate_response(
                messages=messages,
                system_prompt=system_prompt,
                model=model or task.persona_def.model,
                temperature=temperature if temperature is not None else 0.2,
                max_tokens=task.max_tokens
            )

            execution_time = time.perf_counter() - start_time

            return AgentExecution(
                agent_id=task.agent_name,
                response=response,
                execution_time=execution_time,
                token_usage=response.usage_tokens_total or 0,
                success=response.finish_reason != 'error',
                metadata=task.metadata
            )

        except Exception as e:
            log.error(f"Agent {task.agent_name} execution failed: {e}")
            execution_time = time.perf_counter() - start_time
            return AgentExecution(
                agent_id=task.agent_name,
                response=self.provider.ChatResponse(text="", finish_reason="error"),
                execution_time=execution_time,
                success=False,
                error=str(e)
            )

    def _execute_with_quality_review(
        self,
        tasks: List[AgentTask],
        history: Optional[List[Dict[str, Any]]],
        model: Optional[str],
        temperature: Optional[float]
    ) -> List[AgentExecution]:
        """Execute agents with final quality review pass"""
        # Separate content tasks from quality review tasks
        content_tasks = [t for t in tasks if t.agent_name != 'quality-reviewer']
        review_tasks = [t for t in tasks if t.agent_name == 'quality-reviewer']
        
        if not content_tasks:
            return []
        
        # Execute content generation agents
        if self.enable_parallel and len(content_tasks) > 1:
            content_executions = self._execute_parallel(content_tasks, history, model, temperature)
        else:
            content_executions = [
                self._execute_agent(task, history, model, temperature)
                for task in content_tasks
            ]
        
        # If quality reviewer is requested and we have successful content
        if review_tasks and any(e.success for e in content_executions):
            # Merge all successful content for review
            merged_content = "\n\n---\n\n".join([
                f"## {e.agent_id}\n{e.response.text}"
                for e in content_executions if e.success and e.response.text
            ])
            
            review_task = review_tasks[0]
            
            # Create special prompt for quality review
            review_prompt = f"""Review and refine the following content for quality and professionalism.

CRITICAL REQUIREMENTS:
- Remove ALL emojis and casual language
- Eliminate duplicate words/phrases
- Elevate vocabulary to match role level
- Ensure industry-appropriate terminology
- Remove generic recruitment clichés
- Maintain professional tone throughout

CONTENT TO REVIEW:
{merged_content}"""
            
            review_task.prompt = review_prompt
            
            # Execute quality review
            review_execution = self._execute_agent(review_task, [], model, temperature)
            
            if review_execution.success:
                # Return only the reviewed content
                return [review_execution]
        
        return content_executions

    def _execute_parallel(
        self,
        tasks: List[AgentTask],
        history: Optional[List[Dict[str, Any]]],
        model: Optional[str],
        temperature: Optional[float]
    ) -> List[AgentExecution]:
        """Execute multiple agent tasks in parallel"""
        executions = []
        
        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(tasks))) as executor:
            future_to_task = {
                executor.submit(self._execute_agent, task, history, model, temperature): task
                for task in tasks
            }
            
            for future in as_completed(future_to_task):
                try:
                    execution = future.result(timeout=30)
                    executions.append(execution)
                except Exception as e:
                    task = future_to_task[future]
                    log.error(f"Task {task.agent_name} generated exception: {e}")
                    executions.append(AgentExecution(
                        agent_id=task.agent_name,
                        response=self.provider.ChatResponse(text="", finish_reason="error"),
                        execution_time=0.0,
                        success=False,
                        error=str(e)
                    ))
        
        return executions

    def _synthesize_responses(
        self,
        executions: List[AgentExecution],
        persona: str,
        context_types: Dict[str, bool]
    ) -> str:
        """Synthesize responses from multiple agents"""
        successful = [e for e in executions if e.success and e.response.text]
        
        if not successful:
            return "I apologize, but I encountered an error generating the response. Please try again."
        
        # If we have a quality-reviewed response, use it directly
        quality_reviewed = [e for e in successful if e.agent_id == 'quality-reviewer']
        if quality_reviewed:
            return quality_reviewed[0].response.text
        
        # Otherwise, merge responses
        if len(successful) == 1:
            return successful[0].response.text
        
        # Merge multiple responses
        parts = []
        for execution in successful:
            if execution.response.text:
                parts.append(execution.response.text)
        
        return '\n\n---\n\n'.join(parts)


# ============================================================================
# CONVENIENCE FUNCTION
# ============================================================================

def create_orchestrator(
    personas_dir: Optional[Path] = None,
    system_dir: Optional[Path] = None,
    max_workers: int = 4,
    token_budget: int = 150000,
    enable_parallel: bool = True,
    *, orchestrator_class=MultiAgentOrchestrator,
) -> MultiAgentOrchestrator:
    """Factory function to create orchestrator with persona loader"""
    persona_loader = PersonaLoader(personas_dir=personas_dir, system_dir=system_dir)
    return orchestrator_class(
        persona_loader=persona_loader,
        max_workers=max_workers,
        token_budget=token_budget,
        enable_parallel=enable_parallel
    )


def orchestrate_multi_agent_response(
    prompt: str,
    persona: str,
    llm_client: Any,
    model: str,
    temperature: float,
    personas_dir: Path,
    system_dir: Path,
    token_budget: int,
    max_parallel: int = 4,
    *, orchestrator_class=MultiAgentOrchestrator,
) -> Tuple[str, Dict[str, Any]]:
    """
    Wrapper function for multi-agent orchestration.

    Bridges the responses.py interface with the MultiAgentOrchestrator.

    Args:
        prompt: User prompt/message
        persona: Persona identifier (e.g., 'hr_perona', 'hr-pro')
        llm_client: LLM client instance (currently unused, for future use)
        model: Model name to use for generation
        temperature: Temperature parameter for generation
        personas_dir: Path to personas directory
        system_dir: Path to system prompts directory
        token_budget: Maximum token budget for all agents
        max_parallel: Maximum number of parallel agent executions

    Returns:
        Tuple of (merged_response_text, response_metadata_dict)

    Raises:
        Exception: If orchestration fails critically
    """
    try:
        # Create orchestrator with provided configuration
        orchestrator = create_orchestrator(
            orchestrator_class=orchestrator_class,
            personas_dir=personas_dir,
            system_dir=system_dir,
            max_workers=max_parallel,
            token_budget=token_budget,
            enable_parallel=True
        )

        # Execute orchestration
        result: OrchestrationResult = orchestrator.orchestrate(
            user_message=prompt,
            persona=persona,
            history=None,
            model=model,
            temperature=temperature
        )

        # Build metadata dictionary for caller
        metadata = {
            'total_tokens': result.total_tokens,
            'total_time': result.total_time,
            'task_type': result.task_type,
            'synthesis_method': result.synthesis_method,
            'agents_used': result.metadata.get('agents_used', []),
            'successful_agents': result.metadata.get('successful_agents', []),
            'intents': result.metadata.get('intents', {}),
            'context_types': result.metadata.get('context_types', {}),
            'num_executions': len(result.agent_executions),
            'success_rate': (
                len([e for e in result.agent_executions if e.success]) /
                len(result.agent_executions) if result.agent_executions else 0.0
            )
        }

        log.info(
            f"Multi-agent orchestration completed: "
            f"{len(result.agent_executions)} agents, "
            f"{result.total_tokens} tokens, "
            f"{result.total_time:.2f}s"
        )

        return result.primary_response, metadata

    except Exception as e:
        log.error(f"Multi-agent orchestration failed: {e}", exc_info=True)
        # Re-raise to allow caller to handle fallback
        raise


__all__ = [
    'MultiAgentOrchestrator',
    'PersonaLoader',
    'PersonaDefinition',
    'AgentTask',
    'AgentExecution',
    'OrchestrationResult',
    'IndustryContextAnalyzer',
    'AgentPriorityManager',
    'TaskIntentAnalyzer',
    'PersonaAgentMapper',
    'create_orchestrator',
    'orchestrate_multi_agent_response',
]