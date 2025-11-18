# app/api/v1/chatbot/persona_loader.py
# -*- coding: utf-8 -*-
"""
Persona Loader - Loads and parses persona markdown files
Handles both YAML frontmatter and markdown content
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional
from logging import getLogger

log = getLogger(__name__)


@dataclass
class PersonaDefinition:
    """Structured representation of a persona"""
    name: str
    title: str = ""
    description: str = ""
    model: str = "sonnet"
    scope: List[str] = field(default_factory=list)
    facts_source: Optional[str] = None
    content: str = ""
    file_path: Optional[Path] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class PersonaLoader:
    """Loads and manages persona definitions from markdown files"""

    def __init__(self, personas_dir: Optional[Path] = None, system_dir: Optional[Path] = None):
        self.personas_dir = personas_dir
        self.system_dir = system_dir
        self._cache: Dict[str, PersonaDefinition] = {}

    def _parse_frontmatter(self, content: str) -> tuple[Dict[str, Any], str]:
        """Extract YAML frontmatter and remaining content"""
        frontmatter_pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
        match = re.match(frontmatter_pattern, content, re.DOTALL)

        if not match:
            return {}, content

        yaml_content, markdown_content = match.groups()
        metadata = {}

        # Simple YAML parser (handles key: value pairs)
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

    def _find_persona_file(self, persona_id: str) -> Optional[Path]:
        """Find persona file in personas or system directories"""
        candidates = []

        # Check personas directory
        if self.personas_dir:
            candidates.extend([
                self.personas_dir / persona_id / f"{persona_id}-persona.md",
                self.personas_dir / persona_id / f"{persona_id}.md",
                self.personas_dir / persona_id / "persona.md",
            ])

        # Check system directory
        if self.system_dir:
            # System personas are organized in subdirectories
            system_subdirs = [
                "business",
                "commands",
                "content-marketing",
                "document-creator",
                "legal",
            ]
            for subdir in system_subdirs:
                candidates.extend([
                    self.system_dir / "maestro" / subdir / f"{persona_id}.md",
                    self.system_dir / "maestro" / subdir / f"{persona_id}-persona.md",
                ])

        # Find first existing file
        for path in candidates:
            if path.exists() and path.is_file():
                return path

        return None

    def load_persona(self, persona_id: str) -> Optional[PersonaDefinition]:
        """Load a persona by ID"""
        # Check cache first
        if persona_id in self._cache:
            return self._cache[persona_id]

        # Find persona file
        file_path = self._find_persona_file(persona_id)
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
                scope=metadata.get('scope', []),
                facts_source=metadata.get('facts_source'),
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

    def load_multiple(self, persona_ids: List[str]) -> Dict[str, PersonaDefinition]:
        """Load multiple personas at once"""
        result = {}
        for persona_id in persona_ids:
            persona = self.load_persona(persona_id)
            if persona:
                result[persona_id] = persona
        return result

    def get_persona_content(self, persona_id: str) -> str:
        """Get the full content of a persona (frontmatter + markdown)"""
        persona = self.load_persona(persona_id)
        return persona.content if persona else ""

    def clear_cache(self):
        """Clear the persona cache"""
        self._cache.clear()