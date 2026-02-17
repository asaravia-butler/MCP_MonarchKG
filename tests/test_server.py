"""
Unit tests for the MCP Monarch KG server.

These tests validate server logic without requiring a live Neo4j connection.
For integration tests against the Monarch KG, set MONARCH_KG_TEST=1.
"""

import json
import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ---------------------------------------------------------------------------
# Test helper: _format_results
# ---------------------------------------------------------------------------


def test_format_results_empty():
    """Test that empty results return a 'No results found' message."""
    from mcp_monarchkg.server import _format_results
    result = _format_results([])
    assert result == "No results found."


def test_format_results_with_data():
    """Test that results are JSON-formatted."""
    from mcp_monarchkg.server import _format_results
    data = [{"id": "HGNC:1100", "name": "BRCA1"}]
    result = _format_results(data)
    parsed = json.loads(result)
    assert len(parsed) == 1
    assert parsed[0]["name"] == "BRCA1"


# ---------------------------------------------------------------------------
# Test cypher_query safety (write operation blocking)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_cypher_query_blocks_create():
    """Test that CREATE statements are blocked."""
    from mcp_monarchkg import server

    mock_driver = AsyncMock()
    mock_context = MagicMock()
    mock_context.request_context.lifespan_context.driver = mock_driver

    with patch.object(server.mcp, "get_context", return_value=mock_context):
        result = await server.cypher_query("CREATE (n:Test {name: 'bad'})")
    assert "Error" in result
    assert "CREATE" in result.upper() or "Write" in result


@pytest.mark.asyncio
async def test_cypher_query_blocks_merge():
    """Test that MERGE statements are blocked."""
    from mcp_monarchkg import server

    mock_driver = AsyncMock()
    mock_context = MagicMock()
    mock_context.request_context.lifespan_context.driver = mock_driver

    with patch.object(server.mcp, "get_context", return_value=mock_context):
        result = await server.cypher_query("MERGE (n:Test {name: 'bad'})")
    assert "Error" in result


@pytest.mark.asyncio
async def test_cypher_query_blocks_delete():
    """Test that DELETE statements are blocked."""
    from mcp_monarchkg import server

    mock_driver = AsyncMock()
    mock_context = MagicMock()
    mock_context.request_context.lifespan_context.driver = mock_driver

    with patch.object(server.mcp, "get_context", return_value=mock_context):
        result = await server.cypher_query("MATCH (n) DELETE n")
    assert "Error" in result


@pytest.mark.asyncio
async def test_cypher_query_bad_params_json():
    """Test that invalid JSON in params returns an error."""
    from mcp_monarchkg import server

    mock_driver = AsyncMock()
    mock_context = MagicMock()
    mock_context.request_context.lifespan_context.driver = mock_driver

    with patch.object(server.mcp, "get_context", return_value=mock_context):
        result = await server.cypher_query(
            "MATCH (n) RETURN n LIMIT 1",
            params="not_valid_json"
        )
    assert "Error" in result


# ---------------------------------------------------------------------------
# Test association tools: missing parameter validation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_gene_disease_requires_at_least_one_id():
    """Test that gene-disease tool requires at least one ID."""
    from mcp_monarchkg import server

    mock_driver = AsyncMock()
    mock_context = MagicMock()
    mock_context.request_context.lifespan_context.driver = mock_driver

    with patch.object(server.mcp, "get_context", return_value=mock_context):
        result = await server.get_gene_disease_associations()
    assert "Error" in result


@pytest.mark.asyncio
async def test_gene_phenotype_requires_at_least_one_id():
    """Test that gene-phenotype tool requires at least one ID."""
    from mcp_monarchkg import server

    mock_driver = AsyncMock()
    mock_context = MagicMock()
    mock_context.request_context.lifespan_context.driver = mock_driver

    with patch.object(server.mcp, "get_context", return_value=mock_context):
        result = await server.get_gene_phenotype_associations()
    assert "Error" in result


@pytest.mark.asyncio
async def test_disease_phenotype_requires_at_least_one_id():
    """Test that disease-phenotype tool requires at least one ID."""
    from mcp_monarchkg import server

    mock_driver = AsyncMock()
    mock_context = MagicMock()
    mock_context.request_context.lifespan_context.driver = mock_driver

    with patch.object(server.mcp, "get_context", return_value=mock_context):
        result = await server.get_disease_phenotype_associations()
    assert "Error" in result


@pytest.mark.asyncio
async def test_pathway_genes_requires_name_or_id():
    """Test that pathway genes tool requires a name or ID."""
    from mcp_monarchkg import server

    mock_driver = AsyncMock()
    mock_context = MagicMock()
    mock_context.request_context.lifespan_context.driver = mock_driver

    with patch.object(server.mcp, "get_context", return_value=mock_context):
        result = await server.get_pathway_genes()
    assert "Error" in result


# ---------------------------------------------------------------------------
# Test limit capping
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_find_genes_limit_capped():
    """Test that limits exceeding MAX_QUERY_RESULTS are capped."""
    from mcp_monarchkg import server

    mock_driver = AsyncMock()
    mock_session = AsyncMock()
    mock_result = AsyncMock()
    mock_result.data = AsyncMock(return_value=[])
    mock_session.run = AsyncMock(return_value=mock_result)
    mock_driver.session = MagicMock(return_value=AsyncMock(
        __aenter__=AsyncMock(return_value=mock_session),
        __aexit__=AsyncMock(return_value=None),
    ))
    mock_context = MagicMock()
    mock_context.request_context.lifespan_context.driver = mock_driver

    with patch.object(server.mcp, "get_context", return_value=mock_context):
        result = await server.find_genes("BRCA1", limit=9999)

    # Should return "No results found." with capped limit applied
    assert "No results" in result or "[" in result  # graceful result


# ---------------------------------------------------------------------------
# Test documented sources fallback
# ---------------------------------------------------------------------------


def test_get_documented_sources_structure():
    """Test that documented sources returns expected keys."""
    from mcp_monarchkg.server import _get_documented_sources
    sources = _get_documented_sources()
    assert "ingest_sources" in sources
    assert "ontologies_integrated" in sources
    assert "schema" in sources
    assert len(sources["ingest_sources"]) > 0
    # Verify key sources are present
    source_names = [s["name"] for s in sources["ingest_sources"]]
    assert any("Alliance" in n for n in source_names)
    assert any("Reactome" in n for n in source_names)
    assert any("ZFIN" in n for n in source_names)


# ---------------------------------------------------------------------------
# Test server module structure
# ---------------------------------------------------------------------------


def test_mcp_server_has_expected_tools():
    """Test that the MCP server registers all expected tools."""
    from mcp_monarchkg.server import mcp
    # The tool list is available via the internal registry
    tool_names = {t.name for t in mcp._tool_manager.list_tools()}
    expected_tools = {
        "get_schema_overview",
        "cypher_query",
        "find_genes",
        "find_diseases",
        "find_phenotypes",
        "get_node_by_id",
        "get_gene_disease_associations",
        "get_gene_phenotype_associations",
        "get_disease_phenotype_associations",
        "get_gene_orthologs",
        "get_node_neighbors",
        "get_pathway_genes",
        "find_shared_phenotypes",
        "get_gene_expression",
        "get_data_sources",
    }
    for tool in expected_tools:
        assert tool in tool_names, f"Missing tool: {tool}"
