# app/models/employment_role.py
# -*- coding: utf-8 -*-
"""
MongoEngine model for employment_roles collection.

Represents standardized job role definitions including responsibilities,
qualifications, and other role-specific information.
"""

from __future__ import annotations

from typing import List, Optional
from mongoengine import Document, StringField, ListField, EmbeddedDocument
from bson import ObjectId


class EmploymentRole(Document):
    """
    Employment role definition stored in MongoDB.
    
    Used by HR Assistant to retrieve standardized job descriptions,
    responsibilities, and qualifications for various positions.
    """
    
    meta = {
        'collection': 'employment_roles',
        'indexes': [
            'job_title',
            'role_id',
            'class',
            {'fields': ['$job_title', '$job_description'],
             'default_language': 'english',
             'weights': {'job_title': 10, 'job_description': 5}}
        ],
        'ordering': ['job_title']
    }
    
    job_title = StringField(required=True, max_length=200)
    role_id = StringField(required=True, unique=True, max_length=50)
    job_class = StringField(required=True, db_field='class', max_length=100)
    job_description = StringField(required=True)
    responsibilities_and_duties = ListField(StringField(), default=list)
    qualifications_and_skills = ListField(StringField(), default=list)
    
    def __str__(self) -> str:
        return f"{self.job_title} ({self.role_id})"
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            'id': str(self.id),
            'job_title': self.job_title,
            'role_id': self.role_id,
            'class': self.job_class,
            'job_description': self.job_description,
            'responsibilities_and_duties': self.responsibilities_and_duties,
            'qualifications_and_skills': self.qualifications_and_skills,
        }
    
    def to_structured_text(self) -> str:
        """
        Convert to structured text format for agent consumption.
        
        Returns formatted text suitable for inclusion in agent prompts.
        """
        lines = [
            f"# {self.job_title}",
            f"**Role ID:** {self.role_id}",
            f"**Classification:** {self.job_class}",
            "",
            "## Job Description",
            self.job_description,
            "",
        ]
        
        if self.responsibilities_and_duties:
            lines.extend([
                "## Key Responsibilities and Duties",
                ""
            ])
            for i, duty in enumerate(self.responsibilities_and_duties, 1):
                lines.append(f"{i}. {duty}")
            lines.append("")
        
        if self.qualifications_and_skills:
            lines.extend([
                "## Required Qualifications and Skills",
                ""
            ])
            for i, qual in enumerate(self.qualifications_and_skills, 1):
                lines.append(f"{i}. {qual}")
            lines.append("")
        
        return "\n".join(lines)
    
    @classmethod
    def search_by_title(cls, query: str, limit: int = 5) -> List['EmploymentRole']:
        """
        Search employment roles by job title.
        
        Args:
            query: Search query string
            limit: Maximum number of results to return
        
        Returns:
            List of matching EmploymentRole documents
        """
        query_lower = query.lower()
        
        roles = cls.objects(
            job_title__icontains=query_lower
        ).limit(limit)
        
        return list(roles)
    
    @classmethod
    def search_by_text(cls, query: str, limit: int = 5) -> List['EmploymentRole']:
        """
        Full-text search across job title and description.
        
        Args:
            query: Search query string
            limit: Maximum number of results to return
        
        Returns:
            List of matching EmploymentRole documents ordered by relevance
        """
        try:
            roles = cls.objects.search_text(query).limit(limit)
            return list(roles)
        except Exception:
            return cls.search_by_title(query, limit)
    
    @classmethod
    def get_by_role_id(cls, role_id: str) -> Optional['EmploymentRole']:
        """
        Get employment role by role_id.
        
        Args:
            role_id: Unique role identifier (e.g., "BOH-FD-SRM-201")
        
        Returns:
            EmploymentRole document or None if not found
        """
        try:
            return cls.objects(role_id=role_id).first()
        except Exception:
            return None
    
    @classmethod
    def get_by_class(cls, job_class: str, limit: int = 10) -> List['EmploymentRole']:
        """
        Get all employment roles by classification.
        
        Args:
            job_class: Job classification (e.g., "Senior Management")
            limit: Maximum number of results to return
        
        Returns:
            List of matching EmploymentRole documents
        """
        roles = cls.objects(job_class=job_class).limit(limit)
        return list(roles)
    
    @classmethod
    def search_smart(cls, query: str, limit: int = 5) -> List['EmploymentRole']:
        """
        Intelligent search combining multiple strategies.
        
        Tries:
        1. Exact role_id match
        2. Text search
        3. Title contains search
        
        Args:
            query: Search query string
            limit: Maximum number of results to return
        
        Returns:
            List of best matching EmploymentRole documents
        """
        query_clean = query.strip()
        
        exact_role = cls.get_by_role_id(query_clean)
        if exact_role:
            return [exact_role]
        
        text_results = cls.search_by_text(query_clean, limit)
        if text_results:
            return text_results
        
        return cls.search_by_title(query_clean, limit)


__all__ = ['EmploymentRole']