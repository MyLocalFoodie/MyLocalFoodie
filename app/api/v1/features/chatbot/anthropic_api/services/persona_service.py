"""PersonaService - Load and validate persona definitions"""
import os
import re
import logging
from typing import List, Dict, Optional
import yaml

logger = logging.getLogger(__name__)


class PersonaNotFoundError(Exception):
    """Raised when persona doesn't exist."""
    pass


class PersonaValidationError(Exception):
    """Raised when persona validation fails."""
    pass


class PersonaService:
    """Manages persona loading and validation."""

    def __init__(self, persona_directory: str):
        self.persona_directory = persona_directory
        self._persona_cache: Dict[str, Dict] = {}
        logger.info(f"PersonaService initialized with directory: {persona_directory}")

    def load_all_personas(self) -> List[Dict]:
        """
        Scan personas/ dir, load all valid persona definitions.

        Returns:
            List of PersonaMetadata dicts with id, name, description
        """
        personas = []

        if not os.path.exists(self.persona_directory):
            logger.warning(f"Personas directory not found: {self.persona_directory}")
            return personas

        # Scan for subdirectories (each persona has its own folder)
        for item in os.listdir(self.persona_directory):
            persona_path = os.path.join(self.persona_directory, item)

            if not os.path.isdir(persona_path):
                continue

            # Look for persona markdown file (e.g., hr-pro/hr-pro.md)
            persona_file = os.path.join(persona_path, f"{item}.md")

            if not os.path.exists(persona_file):
                logger.debug(f"Persona file not found: {persona_file}")
                continue

            try:
                # Load and validate persona
                persona_data = self._load_persona_file(persona_file)

                # Extract metadata for listing
                personas.append({
                    'id': persona_data.get('id'),
                    'name': persona_data.get('display_name', persona_data.get('id')),
                    'description': persona_data.get('description', ''),
                    'enabled': persona_data.get('enabled', True),
                })

                # Cache full persona data
                self._persona_cache[persona_data['id']] = persona_data

            except Exception as e:
                logger.error(f"Failed to load persona from {persona_file}: {e}")
                continue

        logger.info(f"Loaded {len(personas)} personas")
        return personas

    def get_persona(self, persona_id: str) -> Dict:
        """
        Load full persona definition including system prompt.

        Args:
            persona_id: Persona identifier

        Returns:
            Full PersonaDefinition dict

        Raises:
            PersonaNotFoundError if persona doesn't exist
        """
        # Check cache first
        if persona_id in self._persona_cache:
            return self._persona_cache[persona_id]

        # Look for persona file
        persona_path = os.path.join(self.persona_directory, persona_id, f"{persona_id}.md")

        if not os.path.exists(persona_path):
            raise PersonaNotFoundError(f"Persona '{persona_id}' not found")

        try:
            persona_data = self._load_persona_file(persona_path)
            self._persona_cache[persona_id] = persona_data
            return persona_data

        except Exception as e:
            logger.error(f"Failed to load persona '{persona_id}': {e}")
            raise PersonaNotFoundError(f"Failed to load persona '{persona_id}': {e}")

    def validate_persona(self, persona_path: str) -> Dict:
        """
        Validate persona markdown structure.

        Args:
            persona_path: Path to persona markdown file

        Returns:
            Dict with 'valid' (bool) and 'errors' (list)
        """
        errors = []

        if not os.path.exists(persona_path):
            return {'valid': False, 'errors': ['File does not exist']}

        try:
            with open(persona_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check for YAML frontmatter
            if not content.startswith('---'):
                errors.append("Missing YAML frontmatter")
                return {'valid': False, 'errors': errors}

            # Split frontmatter and content
            parts = content.split('---', 2)
            if len(parts) < 3:
                errors.append("Invalid frontmatter structure")
                return {'valid': False, 'errors': errors}

            # Parse frontmatter
            frontmatter = yaml.safe_load(parts[1])

            # Validate required fields
            required_fields = ['id', 'description']
            for field in required_fields:
                if field not in frontmatter:
                    errors.append(f"Missing required field: {field}")

            # Check system prompt exists
            system_prompt = parts[2].strip()
            if not system_prompt:
                errors.append("Missing system prompt content")

            if errors:
                return {'valid': False, 'errors': errors}

            return {'valid': True, 'errors': []}

        except Exception as e:
            return {'valid': False, 'errors': [str(e)]}

    def _load_persona_file(self, filepath: str) -> Dict:
        """
        Load persona markdown file and parse YAML frontmatter.

        Args:
            filepath: Path to persona .md file

        Returns:
            Dict with persona data and system_prompt
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        # Split YAML frontmatter from markdown content
        if not content.startswith('---'):
            raise PersonaValidationError("Missing YAML frontmatter")

        parts = content.split('---', 2)
        if len(parts) < 3:
            raise PersonaValidationError("Invalid frontmatter structure")

        # Parse YAML
        frontmatter = yaml.safe_load(parts[1])

        # Extract system prompt (content after second ---)
        system_prompt = parts[2].strip()

        # Combine frontmatter and system prompt
        persona_data = frontmatter.copy()
        persona_data['system_prompt'] = system_prompt

        return persona_data
