# ============================================================================
#                        tests/test_import_fixes.py
#       Tests for import error fixes and module compatibility
# ============================================================================
"""
Regression tests verifying fixes for:
1. PyYAML availability (persona_service.py depends on 'yaml')
2. Logging import order in hr-pro/bp.py
3. Correct module names in run.py PRESTART_MODULES
4. Recipe model index compatibility with pymongo 4.x
"""

import importlib
import os
import sys
import tempfile
import textwrap

import pytest
from unittest.mock import MagicMock

# Stub boto3 if not installed (bedrock_service imports it but it's unrelated
# to the persona_service fixes being tested here)
try:
    import boto3  # noqa: F401
except ImportError:
    sys.modules["boto3"] = MagicMock()
    sys.modules["botocore"] = MagicMock()
    sys.modules["botocore.config"] = MagicMock()
    sys.modules["botocore.exceptions"] = MagicMock()

# Also stub bson.ObjectId if needed (chat_service imports it)
try:
    from bson import ObjectId  # noqa: F401
except ImportError:
    bson_mock = MagicMock()
    bson_mock.ObjectId = str
    sys.modules["bson"] = bson_mock


# ============================================================================
# 1. PyYAML availability and persona_service import
# ============================================================================


class TestYamlAvailability:
    """Verify PyYAML is installed and importable."""

    def test_yaml_module_importable(self):
        """yaml (PyYAML) must be importable at the top level."""
        import yaml
        assert hasattr(yaml, "safe_load")
        assert hasattr(yaml, "dump")

    def test_yaml_safe_load_parses_frontmatter(self):
        """yaml.safe_load must correctly parse YAML frontmatter content."""
        import yaml

        sample = textwrap.dedent("""\
            id: test-persona
            display_name: Test Persona
            description: A test persona
            enabled: true
        """)
        result = yaml.safe_load(sample)
        assert result["id"] == "test-persona"
        assert result["display_name"] == "Test Persona"
        assert result["enabled"] is True

    def test_yaml_safe_load_handles_empty(self):
        """yaml.safe_load must handle empty/null input gracefully."""
        import yaml
        assert yaml.safe_load("") is None
        assert yaml.safe_load("---") is None

    def test_persona_service_importable(self):
        """persona_service module must import without ModuleNotFoundError for yaml.

        Uses importlib with spec loading to test persona_service in isolation,
        bypassing the parent chatbot/__init__.py which pulls in an unrelated
        bedrock_service -> boto3 chain.
        """
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "persona_service",
            os.path.join(
                os.path.dirname(__file__), os.pardir,
                "app", "api", "v1", "features", "chatbot",
                "anthropic_api", "services", "persona_service.py",
            ),
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        assert hasattr(mod, "PersonaService")
        assert hasattr(mod, "PersonaNotFoundError")
        assert hasattr(mod, "PersonaValidationError")


class TestPersonaService:
    """Functional tests for PersonaService YAML parsing."""

    def test_load_persona_file_parses_yaml_frontmatter(self, tmp_path):
        """PersonaService._load_persona_file must parse YAML frontmatter correctly."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaService,
        )

        # Create a persona markdown file with YAML frontmatter
        persona_dir = tmp_path / "personas" / "chef-pro"
        persona_dir.mkdir(parents=True)
        persona_file = persona_dir / "chef-pro.md"
        persona_file.write_text(textwrap.dedent("""\
            ---
            id: chef-pro
            display_name: Chef Pro
            description: Professional chef persona
            enabled: true
            ---
            You are a professional chef assistant.
        """))

        service = PersonaService(str(tmp_path / "personas"))
        result = service._load_persona_file(str(persona_file))

        assert result["id"] == "chef-pro"
        assert result["display_name"] == "Chef Pro"
        assert result["description"] == "Professional chef persona"
        assert result["enabled"] is True
        assert "professional chef assistant" in result["system_prompt"]

    def test_load_all_personas_discovers_persona_dirs(self, tmp_path):
        """PersonaService.load_all_personas must scan subdirectories."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaService,
        )

        # Create two persona directories
        for persona_id in ("chef-pro", "hr-pro"):
            persona_dir = tmp_path / persona_id
            persona_dir.mkdir()
            (persona_dir / f"{persona_id}.md").write_text(textwrap.dedent(f"""\
                ---
                id: {persona_id}
                display_name: {persona_id.title()}
                description: Test persona {persona_id}
                ---
                System prompt for {persona_id}.
            """))

        service = PersonaService(str(tmp_path))
        personas = service.load_all_personas()

        assert len(personas) == 2
        ids = {p["id"] for p in personas}
        assert "chef-pro" in ids
        assert "hr-pro" in ids

    def test_get_persona_raises_not_found(self, tmp_path):
        """PersonaService.get_persona must raise PersonaNotFoundError for missing persona."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaNotFoundError,
            PersonaService,
        )

        service = PersonaService(str(tmp_path))
        with pytest.raises(PersonaNotFoundError):
            service.get_persona("nonexistent")

    def test_get_persona_uses_cache(self, tmp_path):
        """PersonaService.get_persona must return cached data on second call."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaService,
        )

        persona_dir = tmp_path / "test-persona"
        persona_dir.mkdir()
        (persona_dir / "test-persona.md").write_text(textwrap.dedent("""\
            ---
            id: test-persona
            description: cached test
            ---
            Prompt text.
        """))

        service = PersonaService(str(tmp_path))
        first = service.get_persona("test-persona")
        second = service.get_persona("test-persona")
        assert first is second  # same object from cache

    def test_validate_persona_valid_file(self, tmp_path):
        """PersonaService.validate_persona returns valid for well-formed files."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaService,
        )

        persona_file = tmp_path / "valid.md"
        persona_file.write_text(textwrap.dedent("""\
            ---
            id: valid-persona
            description: A valid persona
            ---
            System prompt content here.
        """))

        service = PersonaService(str(tmp_path))
        result = service.validate_persona(str(persona_file))
        assert result["valid"] is True
        assert result["errors"] == []

    def test_validate_persona_missing_frontmatter(self, tmp_path):
        """PersonaService.validate_persona rejects files without frontmatter."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaService,
        )

        persona_file = tmp_path / "invalid.md"
        persona_file.write_text("No frontmatter here.")

        service = PersonaService(str(tmp_path))
        result = service.validate_persona(str(persona_file))
        assert result["valid"] is False
        assert any("Missing YAML frontmatter" in e for e in result["errors"])

    def test_validate_persona_missing_required_fields(self, tmp_path):
        """PersonaService.validate_persona rejects files missing required fields."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaService,
        )

        persona_file = tmp_path / "incomplete.md"
        persona_file.write_text(textwrap.dedent("""\
            ---
            name: only-a-name
            ---
            System prompt.
        """))

        service = PersonaService(str(tmp_path))
        result = service.validate_persona(str(persona_file))
        assert result["valid"] is False
        assert any("id" in e for e in result["errors"])
        assert any("description" in e for e in result["errors"])

    def test_load_all_personas_empty_directory(self, tmp_path):
        """PersonaService.load_all_personas returns empty list for empty dir."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaService,
        )

        service = PersonaService(str(tmp_path))
        personas = service.load_all_personas()
        assert personas == []

    def test_load_all_personas_nonexistent_directory(self, tmp_path):
        """PersonaService.load_all_personas returns empty list for missing dir."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaService,
        )

        service = PersonaService(str(tmp_path / "nonexistent"))
        personas = service.load_all_personas()
        assert personas == []


# ============================================================================
# 2. hr-pro/bp.py logging import order
# ============================================================================


class TestHrProBpImportOrder:
    """Verify hr-pro/bp.py imports logging before using it."""

    def test_hr_pro_bp_importable(self):
        """hr-pro/bp.py must import without NameError for 'logging'."""
        mod = importlib.import_module(
            "app.api.v1.features.maestro.personas.hr-pro.bp"
        )
        assert hasattr(mod, "generate_hr_jd")

    def test_hr_pro_bp_has_logger(self):
        """hr-pro/bp.py must have a properly initialized logger."""
        mod = importlib.import_module(
            "app.api.v1.features.maestro.personas.hr-pro.bp"
        )
        assert hasattr(mod, "logger")
        assert hasattr(mod, "log")
        import logging
        assert isinstance(mod.logger, logging.Logger)
        assert isinstance(mod.log, logging.Logger)

    def test_hr_pro_bp_generate_hr_jd_callable(self):
        """generate_hr_jd function must be callable."""
        mod = importlib.import_module(
            "app.api.v1.features.maestro.personas.hr-pro.bp"
        )
        assert callable(mod.generate_hr_jd)

    def test_hr_pro_bp_exports(self):
        """hr-pro/bp.py __all__ must include generate_hr_jd."""
        mod = importlib.import_module(
            "app.api.v1.features.maestro.personas.hr-pro.bp"
        )
        assert "generate_hr_jd" in mod.__all__


# ============================================================================
# 3. run.py PRESTART_MODULES correct module names
# ============================================================================


class TestPrestartModuleNames:
    """Verify PRESTART_MODULES in run.py references correct module paths."""

    def test_prestart_modules_list_exists(self):
        """run.py must define a PRESTART_MODULES list."""
        import run
        assert hasattr(run, "PRESTART_MODULES")
        assert isinstance(run.PRESTART_MODULES, list)
        assert len(run.PRESTART_MODULES) > 0

    def test_maestro_module_names_have_prefix(self):
        """Maestro utility modules must use the maestro_ prefix."""
        import run

        maestro_modules = [
            m for m in run.PRESTART_MODULES
            if "maestro" in m and "utils" in m
        ]
        for mod_name in maestro_modules:
            # Each module's final component should start with 'maestro_'
            final_component = mod_name.rsplit(".", 1)[-1]
            assert final_component.startswith("maestro_"), (
                f"Module '{mod_name}' final component '{final_component}' "
                f"should start with 'maestro_' to match actual file names"
            )

    def test_maestro_enhanced_cache_utils_importable(self):
        """maestro_enhanced_cache_utils must be importable."""
        mod = importlib.import_module(
            "app.utils.chatbot.maestro.maestro_enhanced_cache_utils"
        )
        assert mod is not None

    def test_maestro_security_utils_importable(self):
        """maestro_security_utils must be importable."""
        mod = importlib.import_module(
            "app.utils.chatbot.maestro.maestro_security_utils"
        )
        assert mod is not None

    def test_maestro_performance_monitor_utils_importable(self):
        """maestro_performance_monitor_utils must be importable."""
        mod = importlib.import_module(
            "app.utils.chatbot.maestro.maestro_performance_monitor_utils"
        )
        assert mod is not None

    def test_all_prestart_modules_importable(self):
        """All modules listed in PRESTART_MODULES must be importable."""
        import run

        failures = []
        for mod_name in run.PRESTART_MODULES:
            try:
                importlib.import_module(mod_name)
            except Exception as e:
                failures.append(f"{mod_name}: {e}")

        assert not failures, (
            f"PRESTART_MODULES import failures:\n"
            + "\n".join(f"  - {f}" for f in failures)
        )

    def test_verify_imports_function_exists(self):
        """run.py must define verify_imports function."""
        import run
        assert hasattr(run, "verify_imports")
        assert callable(run.verify_imports)


# ============================================================================
# 4. Recipe model index compatibility (no 'background' kwarg)
# ============================================================================


class TestRecipeModelIndexCompat:
    """Verify Recipe model indexes don't include 'background' key (pymongo 4.x compat)."""

    def test_recipe_model_importable(self):
        """Recipe model must import without errors."""
        from app.models.recipe.recipe_models import Recipe
        assert Recipe is not None

    def test_recipe_meta_indexes_no_background(self):
        """Recipe._meta['indexes'] must not contain 'background' key in any index dict."""
        from app.models.recipe.recipe_models import Recipe

        indexes = Recipe._meta.get("indexes", [])
        for idx in indexes:
            if isinstance(idx, dict):
                assert "background" not in idx, (
                    f"Index {idx} contains 'background' key which causes "
                    f"'multiple values for keyword argument' error with pymongo 4.x"
                )

    def test_ingredient_meta_indexes_no_background(self):
        """Ingredient._meta['indexes'] must not contain 'background' key."""
        from app.models.recipe.recipe_models import Ingredient

        indexes = Ingredient._meta.get("indexes", [])
        for idx in indexes:
            if isinstance(idx, dict):
                assert "background" not in idx, (
                    f"Index {idx} contains 'background' key which causes "
                    f"'multiple values for keyword argument' error with pymongo 4.x"
                )

    def test_recipe_text_index_preserved(self):
        """Text search index on title/description must still be defined."""
        from app.models.recipe.recipe_models import Recipe

        indexes = Recipe._meta.get("indexes", [])
        text_indexes = [
            idx for idx in indexes
            if isinstance(idx, dict) and any(
                f.startswith("$") for f in idx.get("fields", [])
            )
        ]
        assert len(text_indexes) == 1, "Recipe must have exactly one text search index"
        text_idx = text_indexes[0]
        assert "$title" in text_idx["fields"]
        assert "$description" in text_idx["fields"]
        assert text_idx.get("default_language") == "english"

    def test_recipe_compound_indexes_preserved(self):
        """Compound indexes for venue_id and payroll_id sorts must still exist."""
        from app.models.recipe.recipe_models import Recipe

        indexes = Recipe._meta.get("indexes", [])
        compound_fields = [
            tuple(idx["fields"]) for idx in indexes
            if isinstance(idx, dict) and len(idx.get("fields", [])) == 2
        ]
        assert ("venue_id", "-created_at") in compound_fields, (
            "Missing compound index on (venue_id, -created_at)"
        )
        assert ("payroll_id", "-created_at") in compound_fields, (
            "Missing compound index on (payroll_id, -created_at)"
        )

    def test_recipe_unique_index_preserved(self):
        """recipe_id unique index must still be defined."""
        from app.models.recipe.recipe_models import Recipe

        indexes = Recipe._meta.get("indexes", [])
        unique_indexes = [
            idx for idx in indexes
            if isinstance(idx, dict) and idx.get("unique") is True
        ]
        assert any(
            "recipe_id" in idx.get("fields", []) for idx in unique_indexes
        ), "recipe_id unique index must be preserved"

    def test_recipe_meta_collection_name(self):
        """Recipe collection name must remain 'recipes'."""
        from app.models.recipe.recipe_models import Recipe
        assert Recipe._meta["collection"] == "recipes"

    def test_recipe_model_can_instantiate(self):
        """Recipe model must be instantiable without errors."""
        from app.models.recipe.recipe_models import Recipe

        recipe = Recipe(
            title="Test Recipe",
            description="A test recipe for unit testing",
            cuisine="Italian",
            meal_type="main",
        )
        assert recipe.title == "Test Recipe"
        assert recipe.cuisine == "Italian"
        assert recipe.recipe_id is not None  # auto-generated UUID


# ============================================================================
# 5. Cross-cutting: chatbot import chain integrity
# ============================================================================


class TestChatbotImportChain:
    """Verify the full import chain that was broken by the yaml error."""

    def test_persona_service_classes_available(self):
        """PersonaService and PersonaNotFoundError must be importable."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaNotFoundError,
            PersonaService,
        )
        assert PersonaService is not None
        assert PersonaNotFoundError is not None

    def test_persona_service_direct_import(self):
        """persona_service must import cleanly (was blocked by yaml error)."""
        from app.api.v1.features.chatbot.anthropic_api.services.persona_service import (
            PersonaService,
            PersonaNotFoundError,
        )
        assert PersonaService is not None
        assert PersonaNotFoundError is not None

    def test_maestro_utils_init_importable(self):
        """Maestro utils __init__.py must import cleanly."""
        mod = importlib.import_module("app.utils.chatbot.maestro")
        assert mod is not None
        assert hasattr(mod, "__all__")
