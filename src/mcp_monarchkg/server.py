"""
MCP Server for the Monarch Initiative Knowledge Graph (Monarch KG).

This server converts natural language queries into Cypher queries and executes
them against the Monarch KG Neo4j endpoint. The Monarch KG integrates gene,
disease, and phenotype data across species using the Biolink Model.

Monarch KG Neo4j endpoint: neo4j+s://neo4j.monarchinitiative.org:7687
"""

import os
import json
import logging
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, AsyncIterator

from mcp.server.fastmcp import FastMCP
from neo4j import AsyncGraphDatabase, AsyncDriver

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("mcp_monarchkg")

# ---------------------------------------------------------------------------
# Configuration from environment variables
# ---------------------------------------------------------------------------
NEO4J_URI = os.environ.get("NEO4J_URI", "neo4j+s://neo4j.monarchinitiative.org:7687")
NEO4J_USERNAME = os.environ.get("NEO4J_USERNAME", "")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "")
NEO4J_DATABASE = os.environ.get("NEO4J_DATABASE", "neo4j")
INSTRUCTIONS = os.environ.get(
    "INSTRUCTIONS",
    (
        "Query the Monarch KG, a biomedical knowledge graph integrating genes, "
        "sequence variants, diseases, phenotypes, biological processes, molecular "
        "activities, anatomical entities, chemical entities, and their complex "
        "relationships such as gene-disease associations, genetic variants linked "
        "to phenotypes, gene expression patterns, protein interactions, and pathway "
        "information. The graph follows the Biolink Model schema and is stored in "
        "Neo4j. Use Cypher queries to traverse nodes and edges."
    ),
)

MAX_QUERY_RESULTS = int(os.environ.get("MAX_QUERY_RESULTS", "100"))

# ---------------------------------------------------------------------------
# Neo4j lifespan management
# ---------------------------------------------------------------------------


@dataclass
class AppContext:
    driver: AsyncDriver


@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    """Open and close the Neo4j driver around the server lifecycle."""
    logger.info("Connecting to Monarch KG at %s", NEO4J_URI)
    auth = (NEO4J_USERNAME, NEO4J_PASSWORD) if NEO4J_USERNAME else None
    driver = AsyncGraphDatabase.driver(NEO4J_URI, auth=auth)
    try:
        await driver.verify_connectivity()
        logger.info("Successfully connected to Monarch KG Neo4j instance.")
    except Exception as exc:
        logger.error("Failed to connect to Neo4j: %s", exc)
        raise
    try:
        yield AppContext(driver=driver)
    finally:
        await driver.close()
        logger.info("Neo4j driver closed.")


# ---------------------------------------------------------------------------
# FastMCP server
# ---------------------------------------------------------------------------
mcp = FastMCP(
    "Monarch KG MCP Server",
    instructions=INSTRUCTIONS,
    lifespan=app_lifespan,
)

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------


async def _run_query(
    driver: AsyncDriver, cypher: str, params: dict | None = None
) -> list[dict[str, Any]]:
    """Execute a read query and return records as plain dicts."""
    params = params or {}
    async with driver.session(database=NEO4J_DATABASE) as session:
        result = await session.run(cypher, params)
        records = await result.data()
    return records


def _format_results(records: list[dict]) -> str:
    """Convert a list of record dicts to a readable JSON string."""
    if not records:
        return "No results found."
    return json.dumps(records, indent=2, default=str)


def _get_driver() -> AsyncDriver:
    """Retrieve the Neo4j driver from MCP lifespan context."""
    return mcp.get_context().request_context.lifespan_context.driver  # type: ignore


# ---------------------------------------------------------------------------
# MCP Tools
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_schema_overview() -> str:
    """
    Return a high-level overview of the Monarch KG schema:
    node labels, relationship types, and built-in schema description.

    Use this tool first to understand the graph structure before writing
    specific queries.

    Returns:
        JSON with node_labels, relationship_types, and schema description.
    """
    driver = _get_driver()
    node_query = "CALL db.labels() YIELD label RETURN label ORDER BY label"
    rel_query = (
        "CALL db.relationshipTypes() YIELD relationshipType "
        "RETURN relationshipType ORDER BY relationshipType"
    )
    try:
        node_records = await _run_query(driver, node_query)
        rel_records = await _run_query(driver, rel_query)
        node_labels = [r["label"] for r in node_records]
        rel_types = [r["relationshipType"] for r in rel_records]
    except Exception as exc:
        node_labels = []
        rel_types = []
        logger.warning("Schema query failed: %s", exc)

    return json.dumps(
        {
            "node_labels": node_labels,
            "relationship_types": rel_types,
            "biolink_node_categories": [
                "biolink:Gene",
                "biolink:Disease",
                "biolink:PhenotypicFeature",
                "biolink:BiologicalProcess",
                "biolink:MolecularActivity",
                "biolink:AnatomicalEntity",
                "biolink:ChemicalEntity",
                "biolink:Pathway",
                "biolink:SequenceVariant",
                "biolink:Protein",
                "biolink:GrossAnatomicalStructure",
            ],
            "biolink_predicates": [
                "biolink:gene_associated_with_condition",
                "biolink:has_phenotype",
                "biolink:subclass_of",
                "biolink:orthologous_to",
                "biolink:part_of",
                "biolink:causes",
                "biolink:contributes_to",
                "biolink:expressed_in",
                "biolink:enables",
                "biolink:interacts_with",
                "biolink:related_to",
                "biolink:located_in",
                "biolink:participates_in",
                "biolink:has_mode_of_inheritance",
                "biolink:causal_gene_in_disease",
            ],
            "identifier_namespaces": [
                "HGNC (human genes)",
                "NCBIGene (NCBI gene IDs)",
                "ENSEMBL (Ensembl gene IDs)",
                "MONDO (Monarch disease ontology)",
                "OMIM (Online Mendelian Inheritance in Man)",
                "ORPHANET (rare disease IDs)",
                "HP (Human Phenotype Ontology)",
                "GO (Gene Ontology)",
                "REACT (Reactome pathway IDs)",
                "NCBITaxon (taxonomy)",
                "CHEBI (chemical entities)",
                "UBERON (anatomy)",
            ],
        },
        indent=2,
    )


@mcp.tool()
async def cypher_query(cypher: str, params: str = "{}") -> str:
    """
    Execute an arbitrary read-only Cypher query against the Monarch KG Neo4j database.

    The Monarch KG uses the Biolink Model schema. Nodes are labeled with
    Biolink categories (e.g. 'biolink:Gene'). Relationships use Biolink
    predicates as edge types.

    Common node identifier formats (CURIE):
      HGNC:1100, NCBIGene:1101, ENSEMBL:ENSG00000012048  (genes)
      MONDO:0007254, OMIM:100050, ORPHANET:93                (diseases)
      HP:0001250                                              (phenotypes)
      GO:0006915                                              (GO terms)
      REACT:R-HSA-5673001                                     (pathways)

    Example queries:
      MATCH (g {id:'HGNC:1100'})-[r]->(d)
        WHERE any(l IN labels(d) WHERE l CONTAINS 'Disease')
        RETURN g.name, type(r), d.name LIMIT 25

    Args:
        cypher: A read-only Cypher query string. Always include LIMIT.
        params: JSON string of Cypher parameters, e.g. '{"gene_id": "HGNC:1100"}'.

    Returns:
        JSON formatted query results.
    """
    driver = _get_driver()

    # Safety: block write operations
    cypher_upper = cypher.strip().upper()
    write_keywords = ["CREATE ", "MERGE ", "DELETE ", " SET ", "REMOVE ", "DROP ", "DETACH "]
    for kw in write_keywords:
        if kw in cypher_upper:
            return f"Error: Write operations are not allowed. Detected keyword: {kw.strip()}"

    # Inject LIMIT if absent
    if "LIMIT" not in cypher_upper:
        cypher = cypher.rstrip(";").strip() + f" LIMIT {MAX_QUERY_RESULTS}"

    try:
        parameters = json.loads(params)
    except json.JSONDecodeError as exc:
        return f"Error: Invalid JSON in params: {exc}"

    try:
        records = await _run_query(driver, cypher, parameters)
        return _format_results(records)
    except Exception as exc:
        logger.error("Cypher query failed: %s", exc)
        return f"Query error: {exc}"


@mcp.tool()
async def find_genes(
    gene_name: str,
    species: str = "",
    limit: int = 20,
) -> str:
    """
    Search for genes in the Monarch KG by name, symbol, or CURIE identifier.

    Args:
        gene_name: Gene name, symbol, or partial match (case-insensitive).
                   Also accepts full CURIE IDs like 'HGNC:1100'.
        species: Optional species filter, e.g. 'Homo sapiens', 'Mus musculus',
                 'Danio rerio', 'Drosophila melanogaster'.
        limit: Maximum number of results (default 20, max 100).

    Returns:
        JSON list of matching gene nodes with id, name, symbol, species.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    species_clause = (
        "AND toLower(coalesce(n.in_taxon_label,'')) CONTAINS toLower($species)"
        if species
        else ""
    )

    cypher = f"""
    MATCH (n)
    WHERE any(lbl IN labels(n) WHERE lbl CONTAINS 'Gene')
      AND (
        toLower(coalesce(n.name,'')) CONTAINS toLower($gene_name)
        OR toLower(coalesce(n.symbol,'')) CONTAINS toLower($gene_name)
        OR toLower(coalesce(n.id,'')) CONTAINS toLower($gene_name)
      )
      {species_clause}
    RETURN n.id AS id, n.name AS name, n.symbol AS symbol,
           n.in_taxon_label AS species, n.description AS description,
           labels(n) AS categories
    ORDER BY n.name
    LIMIT $limit
    """
    try:
        records = await _run_query(
            driver,
            cypher,
            {"gene_name": gene_name, "species": species, "limit": limit},
        )
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def find_diseases(
    disease_name: str,
    limit: int = 20,
) -> str:
    """
    Search for diseases in the Monarch KG by name or CURIE identifier.

    Disease IDs commonly use MONDO, OMIM, or ORPHANET prefixes.

    Args:
        disease_name: Disease name or partial match (case-insensitive).
                      Also accepts full CURIE IDs like 'MONDO:0007254'.
        limit: Maximum number of results (default 20, max 100).

    Returns:
        JSON list of matching disease nodes with id, name, and description.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    cypher = """
    MATCH (n)
    WHERE any(lbl IN labels(n) WHERE lbl CONTAINS 'Disease')
      AND (
        toLower(coalesce(n.name,'')) CONTAINS toLower($disease_name)
        OR toLower(coalesce(n.id,'')) CONTAINS toLower($disease_name)
      )
    RETURN n.id AS id, n.name AS name, n.description AS description,
           labels(n) AS categories
    ORDER BY n.name
    LIMIT $limit
    """
    try:
        records = await _run_query(
            driver, cypher, {"disease_name": disease_name, "limit": limit}
        )
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def find_phenotypes(
    phenotype_name: str,
    limit: int = 20,
) -> str:
    """
    Search for phenotypic features (HPO terms) in the Monarch KG by name.

    HPO term IDs use the 'HP:' prefix, e.g. HP:0001250 (Seizure).

    Args:
        phenotype_name: Phenotype name or partial match (case-insensitive).
                        Also accepts full HPO IDs like 'HP:0001250'.
        limit: Maximum number of results (default 20, max 100).

    Returns:
        JSON list of matching phenotype nodes.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    cypher = """
    MATCH (n)
    WHERE any(lbl IN labels(n) WHERE lbl CONTAINS 'Phenotyp')
      AND (
        toLower(coalesce(n.name,'')) CONTAINS toLower($phenotype_name)
        OR toLower(coalesce(n.id,'')) CONTAINS toLower($phenotype_name)
      )
    RETURN n.id AS id, n.name AS name, n.description AS description,
           labels(n) AS categories
    ORDER BY n.name
    LIMIT $limit
    """
    try:
        records = await _run_query(
            driver, cypher, {"phenotype_name": phenotype_name, "limit": limit}
        )
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def get_node_by_id(node_id: str) -> str:
    """
    Retrieve all properties and labels for a specific node by its CURIE identifier.

    Args:
        node_id: CURIE identifier, e.g.:
                 'HGNC:1100' (BRCA1 gene)
                 'MONDO:0007254' (breast cancer)
                 'HP:0001250' (Seizure)
                 'NCBIGene:1101' (NCBI gene)
                 'ENSEMBL:ENSG00000012048' (Ensembl gene)
                 'GO:0006915' (apoptotic process)
                 'REACT:R-HSA-5673001' (Reactome pathway)

    Returns:
        JSON object with all node properties and labels, or an error message.
    """
    driver = _get_driver()

    cypher = """
    MATCH (n {id: $node_id})
    RETURN n, labels(n) AS categories
    LIMIT 1
    """
    try:
        records = await _run_query(driver, cypher, {"node_id": node_id})
        if not records:
            return f"No node found with id: {node_id}"
        row = records[0]
        node_props = dict(row["n"])
        node_props["_labels"] = row["categories"]
        return json.dumps(node_props, indent=2, default=str)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def get_gene_disease_associations(
    gene_id: str = "",
    disease_id: str = "",
    limit: int = 20,
) -> str:
    """
    Find gene-disease associations in the Monarch KG.

    Provide at least one of gene_id or disease_id to filter results.
    Returns associations from human and model organism databases.

    Args:
        gene_id: CURIE id of the gene, e.g. 'HGNC:1100' or 'NCBIGene:1101'.
        disease_id: CURIE id of the disease, e.g. 'MONDO:0007254'.
        limit: Maximum number of results (default 20, max 100).

    Returns:
        JSON list of gene-disease association triples with evidence/provenance.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    if not gene_id and not disease_id:
        return "Error: Please provide at least one of gene_id or disease_id."

    gene_clause = "AND g.id = $gene_id" if gene_id else ""
    disease_clause = "AND d.id = $disease_id" if disease_id else ""

    cypher = f"""
    MATCH (g)-[r]->(d)
    WHERE any(lbl IN labels(g) WHERE lbl CONTAINS 'Gene')
      AND any(lbl IN labels(d) WHERE lbl CONTAINS 'Disease')
      {gene_clause}
      {disease_clause}
    RETURN g.id AS gene_id, g.name AS gene_name,
           g.in_taxon_label AS gene_species,
           type(r) AS predicate,
           coalesce(r.publications, []) AS publications,
           coalesce(r.primary_knowledge_source, 'unknown') AS source,
           d.id AS disease_id, d.name AS disease_name
    LIMIT $limit
    """
    try:
        records = await _run_query(
            driver,
            cypher,
            {"gene_id": gene_id, "disease_id": disease_id, "limit": limit},
        )
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def get_gene_phenotype_associations(
    gene_id: str = "",
    phenotype_id: str = "",
    limit: int = 20,
) -> str:
    """
    Find gene-phenotype associations in the Monarch KG.

    Provide at least one of gene_id or phenotype_id.
    Results include human and model organism data.

    Args:
        gene_id: CURIE id of the gene, e.g. 'HGNC:1100' or 'NCBIGene:1101'.
        phenotype_id: CURIE id of the HPO phenotype, e.g. 'HP:0001250'.
        limit: Maximum number of results (default 20, max 100).

    Returns:
        JSON list of gene-phenotype associations with provenance.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    if not gene_id and not phenotype_id:
        return "Error: Please provide at least one of gene_id or phenotype_id."

    gene_clause = "AND g.id = $gene_id" if gene_id else ""
    pheno_clause = "AND p.id = $phenotype_id" if phenotype_id else ""

    cypher = f"""
    MATCH (g)-[r]->(p)
    WHERE any(lbl IN labels(g) WHERE lbl CONTAINS 'Gene')
      AND any(lbl IN labels(p) WHERE lbl CONTAINS 'Phenotyp')
      {gene_clause}
      {pheno_clause}
    RETURN g.id AS gene_id, g.name AS gene_name,
           g.in_taxon_label AS gene_species,
           type(r) AS predicate,
           coalesce(r.publications, []) AS publications,
           coalesce(r.primary_knowledge_source, 'unknown') AS source,
           p.id AS phenotype_id, p.name AS phenotype_name
    LIMIT $limit
    """
    try:
        records = await _run_query(
            driver,
            cypher,
            {"gene_id": gene_id, "phenotype_id": phenotype_id, "limit": limit},
        )
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def get_disease_phenotype_associations(
    disease_id: str = "",
    phenotype_id: str = "",
    limit: int = 20,
) -> str:
    """
    Find disease-phenotype associations in the Monarch KG.

    Provide at least one of disease_id or phenotype_id.

    Args:
        disease_id: CURIE id of the disease, e.g. 'MONDO:0007254'.
        phenotype_id: CURIE id of the HPO phenotype, e.g. 'HP:0001250'.
        limit: Maximum number of results (default 20, max 100).

    Returns:
        JSON list of disease-phenotype associations.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    if not disease_id and not phenotype_id:
        return "Error: Please provide at least one of disease_id or phenotype_id."

    disease_clause = "AND d.id = $disease_id" if disease_id else ""
    pheno_clause = "AND p.id = $phenotype_id" if phenotype_id else ""

    cypher = f"""
    MATCH (d)-[r]->(p)
    WHERE any(lbl IN labels(d) WHERE lbl CONTAINS 'Disease')
      AND any(lbl IN labels(p) WHERE lbl CONTAINS 'Phenotyp')
      {disease_clause}
      {pheno_clause}
    RETURN d.id AS disease_id, d.name AS disease_name,
           type(r) AS predicate,
           coalesce(r.publications, []) AS publications,
           coalesce(r.primary_knowledge_source, 'unknown') AS source,
           p.id AS phenotype_id, p.name AS phenotype_name
    LIMIT $limit
    """
    try:
        records = await _run_query(
            driver,
            cypher,
            {"disease_id": disease_id, "phenotype_id": phenotype_id, "limit": limit},
        )
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def get_gene_orthologs(
    gene_id: str,
    target_species: str = "",
    limit: int = 20,
) -> str:
    """
    Find orthologs (evolutionarily conserved genes) for a given gene across species.

    This is useful for comparative genomics and cross-species phenotype mapping.

    Args:
        gene_id: CURIE id of the query gene, e.g. 'HGNC:1100' (BRCA1).
        target_species: Optional species filter, e.g. 'Mus musculus',
                        'Danio rerio', 'Drosophila melanogaster', 'Caenorhabditis elegans'.
        limit: Maximum number of results (default 20, max 100).

    Returns:
        JSON list of orthologous genes with species and source information.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    species_clause = (
        "AND toLower(coalesce(ortholog.in_taxon_label,'')) CONTAINS toLower($target_species)"
        if target_species
        else ""
    )

    cypher = f"""
    MATCH (g {{id: $gene_id}})-[r]-(ortholog)
    WHERE any(lbl IN labels(ortholog) WHERE lbl CONTAINS 'Gene')
      AND (type(r) CONTAINS 'ortholog' OR type(r) CONTAINS 'Ortholog'
           OR type(r) CONTAINS 'homolog')
      {species_clause}
    RETURN g.id AS source_gene_id, g.name AS source_gene_name,
           g.in_taxon_label AS source_species,
           type(r) AS predicate,
           ortholog.id AS ortholog_id, ortholog.name AS ortholog_name,
           ortholog.in_taxon_label AS ortholog_species,
           coalesce(r.primary_knowledge_source, 'unknown') AS source
    LIMIT $limit
    """
    try:
        records = await _run_query(
            driver,
            cypher,
            {"gene_id": gene_id, "target_species": target_species, "limit": limit},
        )
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def get_node_neighbors(
    node_id: str,
    relationship_type: str = "",
    limit: int = 25,
) -> str:
    """
    Retrieve all directly connected nodes (one-hop neighbors) for a given node.

    This is the most general exploration tool for traversing the Monarch KG.

    Args:
        node_id: CURIE id of the node, e.g. 'MONDO:0007254', 'HGNC:1100',
                 'HP:0001250', 'GO:0006915'.
        relationship_type: Optional relationship type to filter by,
                           e.g. 'biolink:has_phenotype'. Leave empty for all.
        limit: Maximum number of neighbor results (default 25, max 100).

    Returns:
        JSON list of neighboring nodes and their edge relationships.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    if relationship_type:
        cypher = f"""
        MATCH (n {{id: $node_id}})-[r:`{relationship_type}`]-(neighbor)
        RETURN n.id AS source_id, n.name AS source_name,
               type(r) AS relationship, id(r) AS rel_id,
               neighbor.id AS neighbor_id, neighbor.name AS neighbor_name,
               labels(neighbor) AS neighbor_categories
        LIMIT $limit
        """
    else:
        cypher = """
        MATCH (n {id: $node_id})-[r]-(neighbor)
        RETURN n.id AS source_id, n.name AS source_name,
               type(r) AS relationship,
               neighbor.id AS neighbor_id, neighbor.name AS neighbor_name,
               labels(neighbor) AS neighbor_categories
        LIMIT $limit
        """
    try:
        records = await _run_query(driver, cypher, {"node_id": node_id, "limit": limit})
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def get_pathway_genes(
    pathway_name: str = "",
    pathway_id: str = "",
    limit: int = 50,
) -> str:
    """
    Find genes associated with a biological pathway in the Monarch KG.

    Pathway data is sourced from Reactome. Provide either pathway_name or pathway_id.

    Args:
        pathway_name: Pathway name or partial match, e.g. 'MAPK signaling',
                      'apoptosis', 'cell cycle'.
        pathway_id: CURIE id of the pathway, e.g. 'REACT:R-HSA-5673001'.
        limit: Maximum number of results (default 50, max 100).

    Returns:
        JSON list of genes in the pathway with relationship types.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    if pathway_name:
        cypher = """
        MATCH (pw)-[r]-(g)
        WHERE any(lbl IN labels(pw) WHERE lbl CONTAINS 'Pathway')
          AND any(lbl IN labels(g) WHERE lbl CONTAINS 'Gene')
          AND toLower(coalesce(pw.name,'')) CONTAINS toLower($pathway_name)
        RETURN pw.id AS pathway_id, pw.name AS pathway_name,
               g.id AS gene_id, g.name AS gene_name,
               g.in_taxon_label AS species, type(r) AS relationship
        LIMIT $limit
        """
        params: dict = {"pathway_name": pathway_name, "limit": limit}
    elif pathway_id:
        cypher = """
        MATCH (pw {id: $pathway_id})-[r]-(g)
        WHERE any(lbl IN labels(g) WHERE lbl CONTAINS 'Gene')
        RETURN pw.id AS pathway_id, pw.name AS pathway_name,
               g.id AS gene_id, g.name AS gene_name,
               g.in_taxon_label AS species, type(r) AS relationship
        LIMIT $limit
        """
        params = {"pathway_id": pathway_id, "limit": limit}
    else:
        return "Error: Please provide either pathway_name or pathway_id."

    try:
        records = await _run_query(driver, cypher, params)
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def find_shared_phenotypes(
    entity_id_1: str,
    entity_id_2: str,
) -> str:
    """
    Find phenotypes shared between two entities (genes or diseases).

    Useful for comparing genes or diseases based on phenotypic similarity,
    which is the foundation of Monarch's cross-species analysis.

    Args:
        entity_id_1: CURIE id of the first entity (gene or disease),
                     e.g. 'HGNC:1100' or 'MONDO:0007254'.
        entity_id_2: CURIE id of the second entity (gene or disease),
                     e.g. 'HGNC:2200' or 'MONDO:0007003'.

    Returns:
        JSON list of phenotypes (HPO terms) shared by both entities.
    """
    driver = _get_driver()

    cypher = """
    MATCH (e1 {id: $entity_id_1})-[]->(p)<-[]-(e2 {id: $entity_id_2})
    WHERE any(lbl IN labels(p) WHERE lbl CONTAINS 'Phenotyp')
    RETURN p.id AS phenotype_id, p.name AS phenotype_name,
           p.description AS description
    ORDER BY p.name
    LIMIT 100
    """
    try:
        records = await _run_query(
            driver,
            cypher,
            {"entity_id_1": entity_id_1, "entity_id_2": entity_id_2},
        )
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def get_gene_expression(
    gene_id: str,
    anatomical_entity: str = "",
    limit: int = 30,
) -> str:
    """
    Find anatomical expression sites for a gene (from BGee and similar sources).

    Args:
        gene_id: CURIE id of the gene, e.g. 'HGNC:1100' or 'NCBIGene:1101'.
        anatomical_entity: Optional filter by anatomical entity name,
                           e.g. 'brain', 'liver', 'heart'.
        limit: Maximum number of results (default 30, max 100).

    Returns:
        JSON list of gene expression locations.
    """
    driver = _get_driver()
    limit = min(limit, MAX_QUERY_RESULTS)

    anat_clause = (
        "AND toLower(coalesce(a.name,'')) CONTAINS toLower($anatomical_entity)"
        if anatomical_entity
        else ""
    )

    cypher = f"""
    MATCH (g {{id: $gene_id}})-[r]->(a)
    WHERE any(lbl IN labels(a) WHERE lbl CONTAINS 'Anatom'
              OR lbl CONTAINS 'Gross')
      AND (type(r) CONTAINS 'express' OR type(r) CONTAINS 'located')
      {anat_clause}
    RETURN g.id AS gene_id, g.name AS gene_name,
           type(r) AS relationship,
           a.id AS anatomy_id, a.name AS anatomy_name,
           coalesce(r.primary_knowledge_source, 'unknown') AS source
    LIMIT $limit
    """
    try:
        records = await _run_query(
            driver,
            cypher,
            {"gene_id": gene_id, "anatomical_entity": anatomical_entity, "limit": limit},
        )
        return _format_results(records)
    except Exception as exc:
        return f"Query error: {exc}"


@mcp.tool()
async def get_data_sources() -> str:
    """
    Return information about the data sources integrated into the Monarch KG,
    including edge counts by primary knowledge source where available.

    Returns:
        JSON summary of data sources, ontologies, and integration information.
    """
    driver = _get_driver()

    cypher = """
    MATCH ()-[r]->()
    WHERE r.primary_knowledge_source IS NOT NULL
    RETURN r.primary_knowledge_source AS source, count(r) AS edge_count
    ORDER BY edge_count DESC
    LIMIT 50
    """
    try:
        records = await _run_query(driver, cypher)
        if records:
            return json.dumps(
                {
                    "live_source_counts": records,
                    "documented_sources": _get_documented_sources(),
                },
                indent=2,
                default=str,
            )
    except Exception:
        pass

    return json.dumps(
        {"documented_sources": _get_documented_sources()},
        indent=2,
    )


def _get_documented_sources() -> dict:
    """Return static documentation about Monarch KG data sources."""
    return {
        "ingest_sources": [
            {
                "name": "Alliance of Genome Resources",
                "abbrev": "Alliance",
                "url": "https://www.alliancegenome.org",
                "data": "Gene associations across model organisms",
            },
            {
                "name": "BGee",
                "url": "https://bgee.org",
                "data": "Gene expression data across species and tissues",
            },
            {
                "name": "BioGRID",
                "url": "https://thebiogrid.org",
                "data": "Protein and genetic interactions",
            },
            {
                "name": "Comparative Toxicogenomics Database",
                "abbrev": "CTD",
                "url": "http://ctdbase.org",
                "data": "Chemical-gene-disease relationships",
            },
            {
                "name": "Gene Ontology",
                "abbrev": "GO",
                "url": "https://geneontology.org",
                "data": "Functional annotations for genes",
            },
            {
                "name": "HGNC (Human Gene Nomenclature Committee)",
                "url": "https://www.genenames.org",
                "data": "Human gene nomenclature and identifiers",
            },
            {
                "name": "Human Phenotype Ontology Annotations",
                "abbrev": "HPOA",
                "url": "https://hpo.jax.org",
                "data": "Disease-phenotype and gene-phenotype annotations",
            },
            {
                "name": "NCBI Gene",
                "url": "https://www.ncbi.nlm.nih.gov/gene",
                "data": "Gene information across species",
            },
            {
                "name": "Panther",
                "url": "https://www.pantherdb.org",
                "data": "Gene function and orthology",
            },
            {
                "name": "PomBase",
                "url": "https://www.pombase.org",
                "data": "Fission yeast (S. pombe) gene annotations",
            },
            {
                "name": "Reactome",
                "url": "https://reactome.org",
                "data": "Biological pathways and reactions",
            },
            {
                "name": "STRING",
                "url": "https://string-db.org",
                "data": "Protein-protein interaction networks",
            },
            {
                "name": "ZFIN (Zebrafish Information Network)",
                "url": "https://zfin.org",
                "data": "Zebrafish gene and phenotype data",
            },
        ],
        "ontologies_integrated": [
            "HPO - Human Phenotype Ontology (hp.obo)",
            "MONDO - Monarch Disease Ontology",
            "Gene Ontology (GO)",
            "Uberon - Multi-species anatomy ontology",
            "CHEBI - Chemical entities of biological interest",
            "NCBITaxon - NCBI Taxonomy",
            "GENO - Genotype Ontology",
            "UPHENO - Unified Phenotype Ontology",
        ],
        "schema": "Biolink Model v4.x (https://biolink.github.io/biolink-model/)",
        "graph_format": "KGX (Knowledge Graph Exchange)",
        "graph_database": "Neo4j",
        "data_url": "https://data.monarchinitiative.org/monarch-kg-dev/latest/",
        "total_sources": "33+ heterogeneous data sources (as of 2024)",
    }


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    """Run the MCP server using stdio transport (default for Claude Desktop)."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
