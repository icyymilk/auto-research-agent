from __future__ import annotations

import json
import importlib.util
from pathlib import Path

import yaml


PLUGIN_ROOT = Path(__file__).parents[1] / "plugins" / "paperclean-research-workbench"
SKILL_ROOT = PLUGIN_ROOT / "skills" / "research-workbench"


def test_plugin_exposes_skill_and_thin_mcp_adapter() -> None:
    manifest = json.loads((PLUGIN_ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))

    assert manifest["name"] == "paperclean-research-workbench"
    assert manifest["version"] == "0.4.0"
    assert manifest["skills"] == "./skills/"
    assert (SKILL_ROOT / "SKILL.md").is_file()
    assert manifest["mcpServers"] == "./.mcp.json"
    mcp = json.loads((PLUGIN_ROOT / ".mcp.json").read_text(encoding="utf-8"))
    assert mcp["mcpServers"]["paperclean"]["command"] == "./scripts/start-paperclean-mcp"
    assert (PLUGIN_ROOT / "scripts" / "start-paperclean-mcp").is_file()
    assert "apps" not in manifest


def test_workflow_contract_keeps_minimal_safety_and_exact_card_scope() -> None:
    contract = json.loads(
        (SKILL_ROOT / "references" / "workflow-contract.json").read_text(encoding="utf-8")
    )

    assert contract["executor"] == "paperclean-local-zotero"
    assert contract["durable_state"] == ["zotero", "obsidian"]
    assert "fill_empty_fact" in contract["safe_auto_actions"]
    assert "overwrite_nonempty_zotero_fact" in contract["protected_actions"]
    assert "overwrite_obsidian_human_content" in contract["protected_actions"]
    assert "permanently_delete_research_asset" in contract["protected_actions"]
    assert contract["mutation_sequence"] == ["preview", "policy_validate", "logical_apply", "targeted_verify"]
    mutation = contract["zotero_mutation"]
    assert mutation["write_mode"] == "LOCAL_ONLY"
    assert mutation["transport"] == "local_http_api_only"
    assert mutation["local_api_base"] == "http://127.0.0.1:23119/api"
    assert mutation["local_user_library"] == "users/0"
    assert mutation["minimum_zotero_major"] == 10
    assert mutation["local_writer_status"] == "blocked_pending_implementation_and_real_e2e"
    assert mutation["require_server_id"] is True
    assert mutation["credential_env"] == "ZOTERO_LOCAL_API_KEY"
    assert mutation["web_api_write"] == "forbidden"
    assert mutation["remote_fallback"] == "forbidden"
    assert contract["fast_ingest"]["preview_runs"] == 1
    assert contract["fast_ingest"]["second_full_dry_run"] == "exception_only"
    assert contract["fast_ingest"]["vault_mode"] == "target_cards_only"
    assert contract["fast_ingest"]["conversation_output"] == "compact_summary_and_failures"
    assert len(contract["fast_ingest"]["pdf_status"]) == len(set(contract["fast_ingest"]["pdf_status"]))


def test_fast_ingest_reference_is_discoverable() -> None:
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")

    assert "references/fast-ingest.md" in skill
    assert "references/local-only-zotero.md" in skill
    assert (SKILL_ROOT / "references" / "fast-ingest.md").is_file()
    assert (SKILL_ROOT / "references" / "local-only-zotero.md").is_file()
    assert (SKILL_ROOT / "scripts" / "local_zotero_preflight.py").is_file()


def test_skill_is_implicitly_discoverable() -> None:
    config = yaml.safe_load((SKILL_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8"))

    assert config["policy"]["allow_implicit_invocation"] is True
    assert "$research-workbench" in config["interface"]["default_prompt"]


def test_local_preflight_detects_only_nonempty_key_names_without_exposing_values(tmp_path: Path) -> None:
    script = SKILL_ROOT / "scripts" / "local_zotero_preflight.py"
    spec = importlib.util.spec_from_file_location("local_zotero_preflight", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "ZOTERO_LOCAL_API_KEY=\nZOTERO_API_KEY=web-secret-must-not-be-returned\n",
        encoding="utf-8",
    )

    names = module.nonempty_env_names(env_file)

    assert names == {"ZOTERO_API_KEY"}
    assert "web-secret-must-not-be-returned" not in repr(names)
