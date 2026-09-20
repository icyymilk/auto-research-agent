from __future__ import annotations

from typing import Any

from mcp.server import MCPServer

from .agent_api.capabilities import build_capabilities
from .agent_api.health import run_health
from .deep_reading_sync import (
    apply_deep_reading_sync,
    plan_deep_reading_sync,
    verify_deep_reading_sync,
)


mcp = MCPServer("PaperClean")


@mcp.tool()
def paperclean_capabilities() -> dict[str, Any]:
    """Return PaperClean's versioned operations and schema capabilities."""
    return build_capabilities().model_dump(mode="json", exclude_none=True)


@mcp.tool()
def paperclean_health(
    vault: str,
    library_id: str = "0",
    library_type: str = "user",
) -> dict[str, Any]:
    """Check local Zotero and an Obsidian Vault without modifying either."""
    return run_health(
        library_id=library_id,
        library_type=library_type,
        vault=vault,
    ).model_dump(mode="json", exclude_none=True)


@mcp.tool()
def deep_reading_preview(
    source_dir: str,
    vault: str,
    vault_relative_dir: str,
    resource_relative_dir: str,
) -> dict[str, Any]:
    """Preview a ResearchTopics deep-reading batch projection into Obsidian."""
    result = plan_deep_reading_sync(
        source_dir,
        vault,
        vault_relative_dir=vault_relative_dir,
        resource_relative_dir=resource_relative_dir,
    )
    result.pop("_plan", None)
    return result


@mcp.tool()
def deep_reading_apply(
    source_dir: str,
    vault: str,
    vault_relative_dir: str,
    resource_relative_dir: str,
    expected_artifact_hash: str,
    expected_target_hashes: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Apply an unchanged preview; exact old hashes can authorize managed asset updates."""
    return apply_deep_reading_sync(
        source_dir,
        vault,
        vault_relative_dir=vault_relative_dir,
        resource_relative_dir=resource_relative_dir,
        expected_artifact_hash=expected_artifact_hash,
        expected_target_hashes=expected_target_hashes,
    )


@mcp.tool()
def deep_reading_verify(
    source_dir: str,
    vault: str,
    vault_relative_dir: str,
    resource_relative_dir: str,
) -> dict[str, Any]:
    """Verify only the exact files of one ResearchTopics deep-reading batch."""
    return verify_deep_reading_sync(
        source_dir,
        vault,
        vault_relative_dir=vault_relative_dir,
        resource_relative_dir=resource_relative_dir,
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
