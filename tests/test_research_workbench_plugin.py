from __future__ import annotations

import json
from pathlib import Path

import yaml


PLUGIN_ROOT = Path(__file__).parents[1] / "plugins" / "paperclean-research-workbench"
SKILL_ROOT = PLUGIN_ROOT / "skills" / "research-workbench"


def test_plugin_exposes_skill_and_thin_mcp_adapter() -> None:
    manifest = json.loads((PLUGIN_ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))

    assert manifest["name"] == "paperclean-research-workbench"
    assert manifest["version"] == "0.5.2"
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

    assert contract["executor"] == "paperclean-local-ingest"
    assert contract["durable_state"] == ["zotero", "researchtopics", "obsidian"]
    assert "fill_empty_fact" in contract["safe_auto_actions"]
    assert "overwrite_nonempty_zotero_fact" in contract["protected_actions"]
    assert "overwrite_obsidian_human_content" in contract["protected_actions"]
    assert "permanently_delete_research_asset" in contract["protected_actions"]
    assert contract["mutation_sequence"] == ["preview", "policy_validate", "logical_apply", "targeted_verify"]
    mutation = contract["zotero_mutation"]
    assert mutation["write_mode"] == "LOCAL_BRIDGE"
    assert mutation["read_base"] == "http://127.0.0.1:23119/api"
    assert mutation["write_endpoint"] == "http://127.0.0.1:23119/paperclean-bridge/ingest"
    assert mutation["local_user_library"] == "users/0"
    assert 9 in mutation["supported_zotero_major"]
    assert 10 in mutation["supported_zotero_major"]
    assert mutation["credential_required"] is False
    assert mutation["credential_file"] is None
    assert mutation["credential_env"] is None
    assert mutation["ignored_legacy_env"] == ["ZOTERO_API_KEY", "ZOTERO_LOCAL_API_KEY"]
    assert mutation["web_api_write"] == "forbidden"
    assert mutation["remote_fallback"] == "forbidden"
    assert mutation["generic_connector_write"] == "forbidden"
    assert contract["fast_ingest"]["command"] == "paperclean-local-ingest ingest --input <input.json>"
    assert contract["fast_ingest"]["user_visible_preview"] is False
    assert contract["fast_ingest"]["internal_plan_artifacts"] == 1
    assert contract["fast_ingest"]["write_time_rebuild"] is True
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
    assert "paperclean-local-ingest ingest --input <batch.json>" in skill


def test_skill_is_implicitly_discoverable() -> None:
    config = yaml.safe_load((SKILL_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8"))

    assert config["policy"]["allow_implicit_invocation"] is True
    assert "$research-workbench" in config["interface"]["default_prompt"]


def test_skill_makes_no_key_and_no_remote_write_unambiguous() -> None:
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    local = (SKILL_ROOT / "references" / "local-only-zotero.md").read_text(encoding="utf-8")

    assert "needs **no Zotero API key**" in skill
    assert "There is **no key to find, create, copy or load**" in local
    assert "paperclean-bridge/ingest" in skill
    assert "Never call `api.zotero.org`" in skill
