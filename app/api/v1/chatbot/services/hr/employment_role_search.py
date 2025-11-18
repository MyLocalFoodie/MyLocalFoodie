# app/api/v1/chatbot/services/employment_role_search.py
# -*- coding: utf-8 -*-
"""
Employment Role Search Service

Provides MongoDB search capabilities for employment roles.
Integrates with HR Assistant persona to retrieve standardized role definitions.
"""

from __future__ import annotations

import re
from typing import List, Optional, Dict, Any, Tuple
from logging import getLogger
from dataclasses import dataclass, field

log = getLogger(__name__)


@dataclass
class RoleSearchResult:
    """Result from employment role search."""
    role_id: str
    job_title: str
    job_class: str
    job_description: str
    responsibilities: List[str] = field(default_factory=list)
    qualifications: List[str] = field(default_factory=list)
    relevance_score: float = 1.0
    
    def to_structured_text(self) -> str:
        """Convert to structured text for agent consumption."""
        lines = [
            f"# {self.job_title}",
            f"**Role ID:** {self.role_id}",
            f"**Classification:** {self.job_class}",
            "",
            "## Job Description",
            self.job_description,
            "",
        ]
        
        if self.responsibilities:
            lines.extend([
                "## Key Responsibilities and Duties",
                ""
            ])
            for i, duty in enumerate(self.responsibilities, 1):
                lines.append(f"{i}. {duty}")
            lines.append("")
        
        if self.qualifications:
            lines.extend([
                "## Required Qualifications and Skills",
                ""
            ])
            for i, qual in enumerate(self.qualifications, 1):
                lines.append(f"{i}. {qual}")
            lines.append("")
        
        return "\n".join(lines)


class EmploymentRoleSearchService:
    """
    Service for searching employment roles in MongoDB.
    
    Provides intelligent search capabilities with fallback strategies.
    """
    
    @staticmethod
    def extract_role_keywords(query: str) -> List[str]:
        """
        Extract role-related keywords from user query.
        
        Args:
            query: User's query string
        
        Returns:
            List of extracted keywords
        """
        query_lower = query.lower()
        
        role_keywords = []
        
        role_patterns = [
            r'\b(head\s+chef|executive\s+chef|sous\s+chef|senior\s+sous\s+chef)\b',
            r'\b(chef\s+de\s+partie|commis\s+chef|pastry\s+chef)\b',
            r'\b(kitchen\s+manager|culinary\s+director)\b',
            r'\b(line\s+cook|prep\s+cook|station\s+chef)\b',
        ]
        
        for pattern in role_patterns:
            matches = re.findall(pattern, query_lower)
            role_keywords.extend(matches)
        
        level_keywords = []
        if re.search(r'\b(senior|head|executive|lead)\b', query_lower):
            level_keywords.append('senior')
        if re.search(r'\b(fine\s+dining|michelin|hatted|luxury)\b', query_lower):
            level_keywords.append('fine dining')
        
        return role_keywords + level_keywords if role_keywords or level_keywords else [query_lower]
    
    @staticmethod
    def search_roles(query: str, limit: int = 5) -> List[RoleSearchResult]:
        """
        Search employment roles based on query.
        
        Args:
            query: Search query from user
            limit: Maximum number of results
        
        Returns:
            List of RoleSearchResult objects
        """
        try:
            from app.models.employment_role import EmploymentRole
            
            keywords = EmploymentRoleSearchService.extract_role_keywords(query)
            search_query = " ".join(keywords) if keywords else query
            
            roles = EmploymentRole.search_smart(search_query, limit)
            
            results = []
            for role in roles:
                result = RoleSearchResult(
                    role_id=role.role_id,
                    job_title=role.job_title,
                    job_class=role.job_class,
                    job_description=role.job_description,
                    responsibilities=role.responsibilities_and_duties,
                    qualifications=role.qualifications_and_skills,
                    relevance_score=1.0
                )
                results.append(result)
            
            return results
            
        except ImportError as e:
            log.error(f"Failed to import EmploymentRole model: {e}")
            return []
        except Exception as e:
            log.error(f"Employment role search failed: {e}")
            return []
    
    @staticmethod
    def format_results_for_agent(results: List[RoleSearchResult], max_results: int = 3) -> str:
        """
        Format search results for agent consumption.
        
        Args:
            results: List of search results
            max_results: Maximum number of results to include
        
        Returns:
            Formatted text for agent prompt
        """
        if not results:
            return "No matching employment roles found in database."
        
        output = ["=== EMPLOYMENT ROLE DATABASE RESULTS ===\n"]
        
        for i, result in enumerate(results[:max_results], 1):
            output.append(f"### Result {i}: {result.job_title}\n")
            output.append(result.to_structured_text())
            output.append("\n---\n")
        
        output.append("=== END DATABASE RESULTS ===\n")
        
        return "\n".join(output)
    
    @staticmethod
    def get_role_by_id(role_id: str) -> Optional[RoleSearchResult]:
        """
        Get specific role by role_id.
        
        Args:
            role_id: Role identifier (e.g., "BOH-FD-SRM-201")
        
        Returns:
            RoleSearchResult or None
        """
        try:
            from app.models.employment_role import EmploymentRole
            
            role = EmploymentRole.get_by_role_id(role_id)
            if not role:
                return None
            
            return RoleSearchResult(
                role_id=role.role_id,
                job_title=role.job_title,
                job_class=role.job_class,
                job_description=role.job_description,
                responsibilities=role.responsibilities_and_duties,
                qualifications=role.qualifications_and_skills,
                relevance_score=1.0
            )
            
        except Exception as e:
            log.error(f"Failed to get role by ID {role_id}: {e}")
            return None


def search_employment_roles_for_context(query: str, max_results: int = 3) -> str:
    """
    Convenience function to search roles and format for agent context.
    
    Args:
        query: User's query
        max_results: Maximum results to return
    
    Returns:
        Formatted context string for agent prompts
    """
    service = EmploymentRoleSearchService()
    results = service.search_roles(query, limit=max_results)
    return service.format_results_for_agent(results, max_results)


__all__ = [
    'EmploymentRoleSearchService',
    'RoleSearchResult',
    'search_employment_roles_for_context',
]