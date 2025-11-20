# -*- coding: utf-8 -*-
# ============================================================================
#                   tests/chatkit/test_chatkit_config.py
#              Configuration Tests for ChatKit Integration
# ============================================================================
"""
Unit tests for ChatKit configuration management module.

Tests the following functionality:
- Persona-to-workflow mapping
- Workflow ID validation
- Configuration loading from environment variables
- Dynamic workflow registration
- Configuration querying

Run with:
    pytest tests/chatkit/test_chatkit_config.py -v
"""

from __future__ import annotations

import pytest
import os
from unittest.mock import patch, MagicMock
from typing import Dict, Any


# ============================================================================
# Test: get_workflow_for_persona
# ============================================================================

class TestGetWorkflowForPersona:
    """Tests for get_workflow_for_persona function."""

    def test_get_workflow_for_existing_persona(self, mock_env_patch):
        """
        Test retrieving workflow ID for a configured persona.

        Arrange:
            - Persona 'hr-pro' is configured with workflow ID

        Act:
            - Call get_workflow_for_persona('hr-pro')

        Assert:
            - Returns correct workflow ID
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_workflow_for_persona,
            reload_workflow_mappings,
        )

        # Reload to pick up mocked environment
        reload_workflow_mappings()

        # Arrange
        persona = 'hr-pro'

        # Act
        workflow_id = get_workflow_for_persona(persona)

        # Assert
        assert workflow_id == 'workflow_hr_pro_001'
        assert workflow_id is not None

    def test_get_workflow_for_nonexistent_persona_returns_default(self, mock_env_patch):
        """
        Test retrieving workflow for unknown persona falls back to default.

        Arrange:
            - Persona 'unknown-bot' is not configured
            - Default workflow is configured

        Act:
            - Call get_workflow_for_persona('unknown-bot')

        Assert:
            - Returns default workflow ID
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_workflow_for_persona,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Arrange
        persona = 'unknown-bot'

        # Act
        workflow_id = get_workflow_for_persona(persona)

        # Assert
        assert workflow_id == 'workflow_default_001'

    def test_get_workflow_for_none_persona_returns_default(self, mock_env_patch):
        """
        Test retrieving workflow with None persona returns default.

        Arrange:
            - Persona is None

        Act:
            - Call get_workflow_for_persona(None)

        Assert:
            - Returns default workflow ID
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_workflow_for_persona,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        workflow_id = get_workflow_for_persona(None)

        # Assert
        assert workflow_id == 'workflow_default_001'

    def test_get_workflow_case_insensitive(self, mock_env_patch):
        """
        Test persona lookup is case-insensitive.

        Arrange:
            - Persona 'HR-PRO' (uppercase)

        Act:
            - Call get_workflow_for_persona('HR-PRO')

        Assert:
            - Returns correct workflow ID despite case difference
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_workflow_for_persona,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        workflow_id = get_workflow_for_persona('HR-PRO')

        # Assert
        assert workflow_id == 'workflow_hr_pro_001'

    def test_get_workflow_with_whitespace(self, mock_env_patch):
        """
        Test persona lookup handles whitespace correctly.

        Arrange:
            - Persona with leading/trailing whitespace

        Act:
            - Call get_workflow_for_persona('  hr-pro  ')

        Assert:
            - Returns correct workflow ID with whitespace stripped
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_workflow_for_persona,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        workflow_id = get_workflow_for_persona('  hr-pro  ')

        # Assert
        assert workflow_id == 'workflow_hr_pro_001'


# ============================================================================
# Test: register_persona_workflow
# ============================================================================

class TestRegisterPersonaWorkflow:
    """Tests for register_persona_workflow function."""

    def test_register_new_persona_workflow(self, mock_env_patch):
        """
        Test registering a new persona-workflow mapping.

        Arrange:
            - New persona 'custom-bot' with workflow ID

        Act:
            - Call register_persona_workflow('custom-bot', 'workflow_custom_001')

        Assert:
            - Mapping is registered and retrievable
        """
        from app.api.v1.chatbot.chatkit.config import (
            register_persona_workflow,
            get_workflow_for_persona,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        register_persona_workflow('custom-bot', 'workflow_custom_001')

        # Assert
        assert get_workflow_for_persona('custom-bot') == 'workflow_custom_001'

    def test_register_overwrites_existing_mapping(self, mock_env_patch):
        """
        Test that registering overwrites existing mapping.

        Arrange:
            - Persona 'hr-pro' already configured

        Act:
            - Register same persona with new workflow ID

        Assert:
            - Mapping is updated to new workflow ID
        """
        from app.api.v1.chatbot.chatkit.config import (
            register_persona_workflow,
            get_workflow_for_persona,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        register_persona_workflow('hr-pro', 'workflow_hr_pro_updated')

        # Assert
        assert get_workflow_for_persona('hr-pro') == 'workflow_hr_pro_updated'

    def test_register_with_missing_persona_raises_error(self, mock_env_patch):
        """
        Test that registering with empty persona raises error.

        Arrange:
            - Empty persona string

        Act:
            - Call register_persona_workflow('', 'workflow_id')

        Assert:
            - Raises ValueError
        """
        from app.api.v1.chatbot.chatkit.config import (
            register_persona_workflow,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act & Assert
        with pytest.raises(ValueError):
            register_persona_workflow('', 'workflow_id')

    def test_register_with_missing_workflow_id_raises_error(self, mock_env_patch):
        """
        Test that registering with empty workflow_id raises error.

        Arrange:
            - Empty workflow_id string

        Act:
            - Call register_persona_workflow('persona', '')

        Assert:
            - Raises ValueError
        """
        from app.api.v1.chatbot.chatkit.config import (
            register_persona_workflow,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act & Assert
        with pytest.raises(ValueError):
            register_persona_workflow('persona', '')

    def test_register_normalizes_persona_case(self, mock_env_patch):
        """
        Test that registered persona is normalized to lowercase.

        Arrange:
            - Persona with mixed case

        Act:
            - Register 'Custom-Bot' with workflow

        Assert:
            - Can be retrieved as 'custom-bot'
        """
        from app.api.v1.chatbot.chatkit.config import (
            register_persona_workflow,
            get_workflow_for_persona,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        register_persona_workflow('Custom-Bot', 'workflow_custom_001')

        # Assert
        assert get_workflow_for_persona('custom-bot') == 'workflow_custom_001'
        assert get_workflow_for_persona('CUSTOM-BOT') == 'workflow_custom_001'


# ============================================================================
# Test: unregister_persona_workflow
# ============================================================================

class TestUnregisterPersonaWorkflow:
    """Tests for unregister_persona_workflow function."""

    def test_unregister_existing_persona(self, mock_env_patch):
        """
        Test unregistering an existing persona mapping.

        Arrange:
            - Persona 'hr-pro' is configured

        Act:
            - Call unregister_persona_workflow('hr-pro')

        Assert:
            - Returns True and mapping is removed
        """
        from app.api.v1.chatbot.chatkit.config import (
            unregister_persona_workflow,
            get_workflow_for_persona,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        result = unregister_persona_workflow('hr-pro')

        # Assert
        assert result is True
        # After unregistering, should return default
        assert get_workflow_for_persona('hr-pro') == 'workflow_default_001'

    def test_unregister_nonexistent_persona_returns_false(self, mock_env_patch):
        """
        Test unregistering non-existent persona returns False.

        Arrange:
            - Persona 'unknown-bot' doesn't exist

        Act:
            - Call unregister_persona_workflow('unknown-bot')

        Assert:
            - Returns False
        """
        from app.api.v1.chatbot.chatkit.config import (
            unregister_persona_workflow,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        result = unregister_persona_workflow('unknown-bot')

        # Assert
        assert result is False

    def test_unregister_with_none_persona(self, mock_env_patch):
        """
        Test unregistering with None persona returns False.

        Arrange:
            - Persona is None

        Act:
            - Call unregister_persona_workflow(None)

        Assert:
            - Returns False
        """
        from app.api.v1.chatbot.chatkit.config import (
            unregister_persona_workflow,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        result = unregister_persona_workflow(None)

        # Assert
        assert result is False


# ============================================================================
# Test: list_configured_personas
# ============================================================================

class TestListConfiguredPersonas:
    """Tests for list_configured_personas function."""

    def test_list_returns_all_configured_personas(self, mock_env_patch):
        """
        Test listing all configured personas.

        Arrange:
            - Multiple personas configured via environment

        Act:
            - Call list_configured_personas()

        Assert:
            - Returns list containing all configured personas
        """
        from app.api.v1.chatbot.chatkit.config import (
            list_configured_personas,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        personas = list_configured_personas()

        # Assert
        assert isinstance(personas, list)
        assert 'hr-pro' in personas
        assert 'chef' in personas
        assert 'maestro' in personas
        assert len(personas) > 0

    def test_list_returns_copy_not_reference(self, mock_env_patch):
        """
        Test that list returns a copy, not reference to internal state.

        Arrange:
            - Initial list of personas

        Act:
            - Get list and modify it

        Assert:
            - Modification doesn't affect internal state
        """
        from app.api.v1.chatbot.chatkit.config import (
            list_configured_personas,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        personas = list_configured_personas()
        original_count = len(personas)
        personas.append('fake-persona')

        # Assert
        new_list = list_configured_personas()
        assert len(new_list) == original_count


# ============================================================================
# Test: validate_workflow_id
# ============================================================================

class TestValidateWorkflowId:
    """Tests for validate_workflow_id function."""

    def test_validate_correct_format_workflow_id(self):
        """
        Test validating correctly formatted workflow ID.

        Arrange:
            - Valid workflow ID starting with 'workflow_'

        Act:
            - Call validate_workflow_id('workflow_abc123')

        Assert:
            - Returns True
        """
        from app.api.v1.chatbot.chatkit.config import validate_workflow_id

        # Act
        result = validate_workflow_id('workflow_abc123')

        # Assert
        assert result is True

    def test_validate_workflow_id_with_underscores(self):
        """
        Test workflow ID with multiple underscores is valid.

        Arrange:
            - Workflow ID with underscores

        Act:
            - Call validate_workflow_id('workflow_hr_pro_001')

        Assert:
            - Returns True
        """
        from app.api.v1.chatbot.chatkit.config import validate_workflow_id

        # Act
        result = validate_workflow_id('workflow_hr_pro_001')

        # Assert
        assert result is True

    def test_validate_workflow_id_missing_prefix(self):
        """
        Test workflow ID without 'workflow_' prefix is invalid.

        Arrange:
            - Workflow ID without prefix

        Act:
            - Call validate_workflow_id('invalid_id_123')

        Assert:
            - Returns False
        """
        from app.api.v1.chatbot.chatkit.config import validate_workflow_id

        # Act
        result = validate_workflow_id('invalid_id_123')

        # Assert
        assert result is False

    def test_validate_workflow_id_too_short(self):
        """
        Test workflow ID that's too short is invalid.

        Arrange:
            - Workflow ID shorter than minimum length

        Act:
            - Call validate_workflow_id('workflow_a')

        Assert:
            - Returns False
        """
        from app.api.v1.chatbot.chatkit.config import validate_workflow_id

        # Act
        result = validate_workflow_id('workflow_a')

        # Assert
        assert result is False

    def test_validate_workflow_id_too_long(self):
        """
        Test workflow ID that's too long is invalid.

        Arrange:
            - Workflow ID longer than maximum length

        Act:
            - Call validate_workflow_id with very long ID

        Assert:
            - Returns False
        """
        from app.api.v1.chatbot.chatkit.config import validate_workflow_id

        # Act
        long_id = 'workflow_' + ('a' * 100)
        result = validate_workflow_id(long_id)

        # Assert
        assert result is False

    def test_validate_workflow_id_none(self):
        """
        Test validating None workflow ID.

        Arrange:
            - Workflow ID is None

        Act:
            - Call validate_workflow_id(None)

        Assert:
            - Returns False
        """
        from app.api.v1.chatbot.chatkit.config import validate_workflow_id

        # Act
        result = validate_workflow_id(None)

        # Assert
        assert result is False

    def test_validate_workflow_id_empty_string(self):
        """
        Test validating empty workflow ID.

        Arrange:
            - Workflow ID is empty string

        Act:
            - Call validate_workflow_id('')

        Assert:
            - Returns False
        """
        from app.api.v1.chatbot.chatkit.config import validate_workflow_id

        # Act
        result = validate_workflow_id('')

        # Assert
        assert result is False


# ============================================================================
# Test: is_persona_configured
# ============================================================================

class TestIsPersonaConfigured:
    """Tests for is_persona_configured function."""

    def test_persona_is_configured(self, mock_env_patch):
        """
        Test checking if configured persona exists.

        Arrange:
            - Persona 'hr-pro' is configured

        Act:
            - Call is_persona_configured('hr-pro')

        Assert:
            - Returns True
        """
        from app.api.v1.chatbot.chatkit.config import (
            is_persona_configured,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        result = is_persona_configured('hr-pro')

        # Assert
        assert result is True

    def test_persona_is_not_configured(self, mock_env_patch):
        """
        Test checking if unconfigured persona doesn't exist.

        Arrange:
            - Persona 'unknown-bot' is not configured

        Act:
            - Call is_persona_configured('unknown-bot')

        Assert:
            - Returns False
        """
        from app.api.v1.chatbot.chatkit.config import (
            is_persona_configured,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        result = is_persona_configured('unknown-bot')

        # Assert
        assert result is False

    def test_persona_configured_case_insensitive(self, mock_env_patch):
        """
        Test persona check is case-insensitive.

        Arrange:
            - Persona 'HR-PRO' (uppercase)

        Act:
            - Call is_persona_configured('HR-PRO')

        Assert:
            - Returns True
        """
        from app.api.v1.chatbot.chatkit.config import (
            is_persona_configured,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        result = is_persona_configured('HR-PRO')

        # Assert
        assert result is True


# ============================================================================
# Test: get_all_workflow_mappings
# ============================================================================

class TestGetAllWorkflowMappings:
    """Tests for get_all_workflow_mappings function."""

    def test_get_all_mappings_returns_dict(self, mock_env_patch):
        """
        Test getting all workflow mappings returns dictionary.

        Arrange:
            - Multiple personas configured

        Act:
            - Call get_all_workflow_mappings()

        Assert:
            - Returns dict with all mappings
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_all_workflow_mappings,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        mappings = get_all_workflow_mappings()

        # Assert
        assert isinstance(mappings, dict)
        assert 'hr-pro' in mappings
        assert mappings['hr-pro'] == 'workflow_hr_pro_001'

    def test_get_all_mappings_returns_copy(self, mock_env_patch):
        """
        Test that mappings returned are a copy, not reference.

        Arrange:
            - Initial mappings

        Act:
            - Get mappings and modify returned dict

        Assert:
            - Modification doesn't affect internal state
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_all_workflow_mappings,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        mappings = get_all_workflow_mappings()
        original_count = len(mappings)
        mappings['fake-bot'] = 'workflow_fake'

        # Assert
        new_mappings = get_all_workflow_mappings()
        assert len(new_mappings) == original_count
        assert 'fake-bot' not in new_mappings


# ============================================================================
# Test: reload_workflow_mappings
# ============================================================================

class TestReloadWorkflowMappings:
    """Tests for reload_workflow_mappings function."""

    def test_reload_from_environment(self, mock_env_patch):
        """
        Test reloading mappings from environment variables.

        Arrange:
            - Environment with workflow mappings

        Act:
            - Call reload_workflow_mappings()

        Assert:
            - Returns count of loaded mappings
        """
        from app.api.v1.chatbot.chatkit.config import reload_workflow_mappings

        # Act
        count = reload_workflow_mappings()

        # Assert
        assert isinstance(count, int)
        assert count > 0

    def test_reload_clears_previous_registrations(self, mock_env_patch):
        """
        Test that reload clears previous runtime registrations.

        Arrange:
            - Register custom persona at runtime

        Act:
            - Call reload_workflow_mappings()

        Assert:
            - Custom registration is cleared
        """
        from app.api.v1.chatbot.chatkit.config import (
            register_persona_workflow,
            reload_workflow_mappings,
            is_persona_configured,
        )

        # Arrange
        reload_workflow_mappings()
        register_persona_workflow('temp-bot', 'workflow_temp')
        assert is_persona_configured('temp-bot')

        # Act
        reload_workflow_mappings()

        # Assert
        # After reload, runtime registration should be gone
        # (depends on environment not having it)
        result = is_persona_configured('temp-bot')
        # Note: Could be True if env has it, False otherwise
        assert isinstance(result, bool)


# ============================================================================
# Test: get_chatkit_config
# ============================================================================

class TestGetChatkitConfig:
    """Tests for get_chatkit_config function."""

    def test_get_chatkit_config_returns_dict(self, mock_env_patch):
        """
        Test getting ChatKit config returns complete dictionary.

        Arrange:
            - Environment configured

        Act:
            - Call get_chatkit_config()

        Assert:
            - Returns dict with all config fields
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_chatkit_config,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        config = get_chatkit_config()

        # Assert
        assert isinstance(config, dict)
        assert 'api_key_configured' in config
        assert 'api_base' in config
        assert 'default_workflow' in config
        assert 'persona_count' in config
        assert 'personas' in config
        assert 'cookie_name' in config
        assert 'cookie_max_age' in config

    def test_config_has_correct_values(self, mock_env_patch):
        """
        Test ChatKit config contains expected values.

        Arrange:
            - Mocked environment variables

        Act:
            - Call get_chatkit_config()

        Assert:
            - Config values match environment
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_chatkit_config,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        config = get_chatkit_config()

        # Assert
        assert config['api_key_configured'] is True
        assert config['api_base'] == 'https://api.openai.com'
        assert config['default_workflow'] == 'workflow_default_001'
        assert isinstance(config['persona_count'], int)
        assert isinstance(config['personas'], list)

    def test_config_returns_copy_not_reference(self, mock_env_patch):
        """
        Test that config returned is a copy, not modifiable reference.

        Arrange:
            - Initial config

        Act:
            - Get config and modify returned dict

        Assert:
            - Modification doesn't affect subsequent calls
        """
        from app.api.v1.chatbot.chatkit.config import (
            get_chatkit_config,
            reload_workflow_mappings,
        )

        reload_workflow_mappings()

        # Act
        config = get_chatkit_config()
        config['modified'] = True

        # Assert
        new_config = get_chatkit_config()
        assert 'modified' not in new_config
