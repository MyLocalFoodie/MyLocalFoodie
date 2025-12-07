# app/api/v1/chatbot/task_classifier.py
# -*- coding: utf-8 -*-
"""
Task Classifier - Determines which personas/agents are needed for a given task
Uses pattern matching and keyword detection to classify user requests
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Set
from logging import getLogger

log = getLogger(__name__)


@dataclass
class TaskClassification:
    """Result of task classification"""
    task_type: str
    primary_persona: str
    supporting_personas: List[str] = field(default_factory=list)
    requires_legal: bool = False
    requires_documents: bool = False
    requires_content: bool = False
    confidence: float = 1.0
    keywords: Set[str] = field(default_factory=set)


class TaskClassifier:
    """Classifies tasks and determines required agent ensemble"""

    # Document-related keywords
    DOC_KEYWORDS = {
        'draft', 'write', 'create', 'generate', 'produce', 'prepare',
        'document', 'template', 'policy', 'handbook', 'manual', 'guide',
        'letter', 'memo', 'report', 'contract', 'agreement', 'form'
    }

    # Legal-related keywords
    LEGAL_KEYWORDS = {
        'contract', 'agreement', 'legal', 'compliance', 'regulatory',
        'policy', 'terms', 'conditions', 'liability', 'disclaimer',
        'employment contract', 'disciplinary', 'termination', 'severance',
        'non-compete', 'confidentiality', 'nda', 'privacy policy'
    }

    # Content marketing keywords
    CONTENT_KEYWORDS = {
        'advertisement', 'ad', 'job posting', 'job ad', 'vacancy',
        'recruitment ad', 'job description', 'jd', 'marketing',
        'announcement', 'communication', 'email', 'message'
    }

    # HR-specific tasks
    HR_HIRING_KEYWORDS = {
        'hire', 'hiring', 'recruit', 'recruitment', 'interview', 'candidate',
        'job description', 'jd', 'position', 'role', 'vacancy', 'opening'
    }

    HR_ONBOARDING_KEYWORDS = {
        'onboard', 'onboarding', 'new hire', 'orientation', 'induction',
        'welcome', 'first day', '30/60/90', 'training plan'
    }

    HR_OFFBOARDING_KEYWORDS = {
        'offboard', 'offboarding', 'exit', 'departure', 'resignation',
        'termination', 'separation', 'leave', 'layoff'
    }

    HR_PERFORMANCE_KEYWORDS = {
        'performance', 'review', 'evaluation', 'appraisal', 'feedback',
        'pip', 'improvement plan', 'goal', 'objective', 'kpi'
    }

    HR_POLICY_KEYWORDS = {
        'policy', 'procedure', 'guideline', 'rule', 'regulation',
        'pto', 'leave', 'time off', 'vacation', 'sick leave'
    }

    def __init__(self):
        self.classification_rules = self._build_classification_rules()

    def _build_classification_rules(self) -> List[dict]:
        """Build classification rules with priority order"""
        return [
            # Job vacancy advertisement
            {
                'pattern': r'(job\s+(ad|advertisement|posting|vacancy)|recruitment\s+ad)',
                'keywords': self.CONTENT_KEYWORDS | self.HR_HIRING_KEYWORDS,
                'task_type': 'job_advertisement',
                'primary_persona': 'hr-pro',
                'supporting': ['docs-architect', 'content-marketer', 'doc-generate'],
                'requires_documents': True,
                'requires_content': True,
            },
            # Employment contract
            {
                'pattern': r'(employment\s+contract|offer\s+letter|employment\s+agreement)',
                'keywords': self.LEGAL_KEYWORDS | {'employment', 'contract', 'offer'},
                'task_type': 'employment_contract',
                'primary_persona': 'hr-pro',
                'supporting': ['docs-architect', 'content-marketer', 'doc-generate', 'legal-advisor'],
                'requires_documents': True,
                'requires_legal': True,
            },
            # Disciplinary template
            {
                'pattern': r'(disciplinary|discipline|warning|misconduct|violation)',
                'keywords': self.LEGAL_KEYWORDS | {'disciplinary', 'warning', 'misconduct'},
                'task_type': 'disciplinary_document',
                'primary_persona': 'hr-pro',
                'supporting': ['docs-architect', 'content-marketer', 'doc-generate', 'legal-advisor'],
                'requires_documents': True,
                'requires_legal': True,
            },
            # Performance improvement plan
            {
                'pattern': r'(pip|performance\s+improvement|improvement\s+plan)',
                'keywords': self.HR_PERFORMANCE_KEYWORDS | self.LEGAL_KEYWORDS,
                'task_type': 'performance_improvement',
                'primary_persona': 'hr-pro',
                'supporting': ['docs-architect', 'doc-generate', 'legal-advisor'],
                'requires_documents': True,
                'requires_legal': True,
            },
            # HR policy document
            {
                'pattern': r'(policy|procedure|guideline|handbook)',
                'keywords': self.HR_POLICY_KEYWORDS | self.DOC_KEYWORDS,
                'task_type': 'hr_policy',
                'primary_persona': 'hr-pro',
                'supporting': ['docs-architect', 'doc-generate', 'legal-advisor'],
                'requires_documents': True,
                'requires_legal': True,
            },
            # Onboarding materials
            {
                'pattern': r'(onboard|orientation|induction|new\s+hire)',
                'keywords': self.HR_ONBOARDING_KEYWORDS | self.DOC_KEYWORDS,
                'task_type': 'onboarding',
                'primary_persona': 'hr-pro',
                'supporting': ['docs-architect', 'doc-generate'],
                'requires_documents': True,
            },
            # Offboarding materials
            {
                'pattern': r'(offboard|exit|separation|termination)',
                'keywords': self.HR_OFFBOARDING_KEYWORDS | self.DOC_KEYWORDS,
                'task_type': 'offboarding',
                'primary_persona': 'hr-pro',
                'supporting': ['docs-architect', 'doc-generate', 'legal-advisor'],
                'requires_documents': True,
                'requires_legal': True,
            },
            # Interview materials
            {
                'pattern': r'(interview|structured\s+interview|interview\s+kit|scorecard)',
                'keywords': self.HR_HIRING_KEYWORDS | {'interview', 'question', 'scorecard'},
                'task_type': 'interview_materials',
                'primary_persona': 'hr-pro',
                'supporting': ['docs-architect', 'doc-generate'],
                'requires_documents': True,
            },
            # General HR document
            {
                'pattern': r'(hr|human\s+resources)',
                'keywords': self.DOC_KEYWORDS,
                'task_type': 'hr_document',
                'primary_persona': 'hr-pro',
                'supporting': ['docs-architect', 'doc-generate'],
                'requires_documents': True,
            },
        ]

    def classify(self, user_message: str, persona: str = "default") -> TaskClassification:
        """Classify a user message and determine required personas"""
        message_lower = user_message.lower()
        
        # Extract keywords from message
        found_keywords = set()
        for keyword in (self.DOC_KEYWORDS | self.LEGAL_KEYWORDS | 
                       self.CONTENT_KEYWORDS | self.HR_HIRING_KEYWORDS |
                       self.HR_ONBOARDING_KEYWORDS | self.HR_OFFBOARDING_KEYWORDS |
                       self.HR_PERFORMANCE_KEYWORDS | self.HR_POLICY_KEYWORDS):
            if keyword in message_lower:
                found_keywords.add(keyword)

        # Try to match against classification rules
        for rule in self.classification_rules:
            # Check pattern match
            pattern_match = re.search(rule['pattern'], message_lower, re.IGNORECASE)
            
            # Check keyword overlap
            rule_keywords = rule.get('keywords', set())
            keyword_overlap = len(found_keywords & rule_keywords)
            
            # If pattern matches or significant keyword overlap
            if pattern_match or keyword_overlap >= 2:
                return TaskClassification(
                    task_type=rule['task_type'],
                    primary_persona=rule['primary_persona'],
                    supporting_personas=rule.get('supporting', []),
                    requires_legal=rule.get('requires_legal', False),
                    requires_documents=rule.get('requires_documents', False),
                    requires_content=rule.get('requires_content', False),
                    confidence=1.0 if pattern_match else 0.7,
                    keywords=found_keywords
                )

        # Default classification based on persona
        if persona and persona != "default":
            # If a specific persona is selected, use it as primary
            supporting = []
            requires_doc = any(kw in found_keywords for kw in self.DOC_KEYWORDS)
            requires_legal = any(kw in found_keywords for kw in self.LEGAL_KEYWORDS)
            requires_content = any(kw in found_keywords for kw in self.CONTENT_KEYWORDS)

            if requires_doc:
                supporting.extend(['docs-architect', 'doc-generate'])
            if requires_legal:
                supporting.append('legal-advisor')
            if requires_content:
                supporting.append('content-marketer')

            return TaskClassification(
                task_type='general',
                primary_persona=persona,
                supporting_personas=supporting,
                requires_legal=requires_legal,
                requires_documents=requires_doc,
                requires_content=requires_content,
                confidence=0.5,
                keywords=found_keywords
            )

        # Fallback: simple conversation
        return TaskClassification(
            task_type='conversation',
            primary_persona='default',
            supporting_personas=[],
            confidence=0.3,
            keywords=found_keywords
        )

    def should_use_multi_agent(self, classification: TaskClassification) -> bool:
        """Determine if multi-agent orchestration is needed"""
        return len(classification.supporting_personas) > 0

    def get_agent_order(self, classification: TaskClassification) -> List[str]:
        """Get the execution order for agents"""
        # Primary persona always goes first
        agents = [classification.primary_persona]
        
        # Add supporting agents in optimal order
        # docs-architect should go before doc-generate
        # legal-advisor should be consulted early
        # content-marketer should be near the end for refinement
        
        preferred_order = [
            'legal-advisor',      # Legal review first
            'docs-architect',     # Architecture/structure
            'doc-generate',       # Document generation
            'business-analyst',   # Business analysis
            'content-marketer',   # Content polish
            'search-specialist',  # SEO optimization (if needed)
        ]
        
        for agent in preferred_order:
            if agent in classification.supporting_personas and agent not in agents:
                agents.append(agent)
        
        # Add any remaining agents
        for agent in classification.supporting_personas:
            if agent not in agents:
                agents.append(agent)
        
        return agents