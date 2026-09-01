from __future__ import annotations

import json
from pathlib import Path

import yaml


PLUGIN_ROOT = Path(__file__).parents[1] / "plugins" / "paperclean-research-workbench"
SKILL_ROOT = PLUGIN_ROOT / "skills" / "research-workbench"


def test_plugin_exposes_skill_without_new_runtime() -> None:
    manifest = json.loads((PLUGIN_ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))

    assert manifest["name"] == "paperclean-research-workbench"
    assert manifest["skills"] == "./skills/"
    assert (SKILL_ROOT / "SKILL.md").is_file()
    assert "mcpServers" not in manifest
    assert "apps" not in manifest


def test_workflow_contract_keeps_one_executor_and_three_state_stores() -> None:
    contract = json.loads(
        (SKILL_ROOT / "references" / "workflow-contract.json").read_text(encoding="utf-8")
    )

    assert contract["supervisor"] == "codex-conversation"
    assert contract["executor"] == "paperclean-cli"
    assert contract["durable_state"] == ["zotero", "obsidian", "curation-version"]
    assert set(contract["not_runtime_dependencies"]) == {"research-orchestrator", "langgraph"}
    assert "fill_empty_fact" in contract["safe_auto_actions"]
    assert "overwrite_nonempty_zotero_fact" in contract["protected_actions"]
    assert "overwrite_obsidian_human_content" in contract["protected_actions"]
    assert "permanently_delete_research_asset" in contract["protected_actions"]
    assert contract["mutation_sequence"] == [
        "preview",
        "policy_validate",
        "apply",
        "verify",
        "archive_version",
    ]


def test_skill_is_implicitly_discoverable() -> None:
    config = yaml.safe_load((SKILL_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8"))

    assert config["policy"]["allow_implicit_invocation"] is True
    assert "$research-workbench" in config["interface"]["default_prompt"]
