# MCP Monarch KG Server API Reference

## Server Information

- **Server name:** Monarch KG MCP Server
- **Transport:** stdio (for Claude Desktop / VS Code)
- **Protocol:** Model Context Protocol (MCP)
- **Neo4j version:** 5.x (Neo4j Bolt protocol)

## Tools

### `get_schema_overview`

Returns a comprehensive overview of the Monarch KG schema.

**Parameters:** None

**Returns:** JSON with:
- `node_labels`: List of all Neo4j node labels in the graph
- `relationship_types`: List of all edge relationship types
- `biolink_node_categories`: Standard Biolink node categories
- `biolink_predicates`: Common Biolink edge predicates
- `identifier_namespaces`: CURIE prefix descriptions

**Use when:** Starting to explore the graph or verifying available labels.

---

### `cypher_query`

Execute any read-only Cypher query against the Monarch KG.

**Parameters:**
- `cypher` (str, required): Cypher query string. Write operations are blocked.
- `params` (str, optional): JSON string of parameters. Default: `"{}"`

**Returns:** JSON formatted query results, or an error message.

**Notes:**
- Write keywords (`CREATE`, `MERGE`, `DELETE`, `SET`, `REMOVE`, `DROP`, `DETACH`) are blocked
- A `LIMIT` clause is automatically appended if missing (default: 100)
- Biolink labels with colons require backticks in Cypher: `` `biolink:Gene` ``

**Example:**
```python
cypher = """
MATCH (g)-[r]->(d)
WHERE any(lbl IN labels(g) WHERE lbl CONTAINS 'Gene')
  AND any(lbl IN labels(d) WHERE lbl CONTAINS 'Disease')
  AND g.id = $gene_id
RETURN g.name, type(r), d.name, d.id
LIMIT 25
"""
params = '{"gene_id": "HGNC:1100"}'
```

---

### `find_genes`

Search for genes by name, symbol, or CURIE identifier.

**Parameters:**
- `gene_name` (str, required): Name, symbol, or partial match. Also accepts CURIEs.
- `species` (str, optional): Species filter, e.g. `"Homo sapiens"`, `"Mus musculus"`.
- `limit` (int, optional): Max results. Default: 20, max: 100.

**Returns:** JSON list with fields: `id`, `name`, `symbol`, `species`, `description`, `categories`.

---

### `find_diseases`

Search for diseases by name or CURIE identifier.

**Parameters:**
- `disease_name` (str, required): Disease name or CURIE (MONDO, OMIM, ORPHANET).
- `limit` (int, optional): Max results. Default: 20, max: 100.

**Returns:** JSON list with fields: `id`, `name`, `description`, `categories`.

---

### `find_phenotypes`

Search for HPO phenotypic features by name or HP ID.

**Parameters:**
- `phenotype_name` (str, required): Phenotype name or HP CURIE.
- `limit` (int, optional): Max results. Default: 20, max: 100.

**Returns:** JSON list with fields: `id`, `name`, `description`, `categories`.

---

### `get_node_by_id`

Retrieve all properties of a specific node by its CURIE ID.

**Parameters:**
- `node_id` (str, required): CURIE identifier, e.g. `"HGNC:1100"`, `"MONDO:0007254"`.

**Returns:** JSON object with all node properties plus `_labels`.

---

### `get_gene_disease_associations`

Find gene-disease associations.

**Parameters:**
- `gene_id` (str, optional): Gene CURIE, e.g. `"HGNC:1100"`.
- `disease_id` (str, optional): Disease CURIE, e.g. `"MONDO:0007254"`.
- `limit` (int, optional): Max results. Default: 20, max: 100.

**Returns:** JSON list with fields: `gene_id`, `gene_name`, `gene_species`, `predicate`, `publications`, `source`, `disease_id`, `disease_name`.

**Note:** At least one of `gene_id` or `disease_id` must be provided.

---

### `get_gene_phenotype_associations`

Find gene-phenotype associations.

**Parameters:**
- `gene_id` (str, optional): Gene CURIE.
- `phenotype_id` (str, optional): HPO CURIE, e.g. `"HP:0001250"`.
- `limit` (int, optional): Max results. Default: 20, max: 100.

**Returns:** JSON list with gene-phenotype association data and provenance.

---

### `get_disease_phenotype_associations`

Find disease-phenotype associations.

**Parameters:**
- `disease_id` (str, optional): Disease CURIE.
- `phenotype_id` (str, optional): HPO CURIE.
- `limit` (int, optional): Max results. Default: 20, max: 100.

**Returns:** JSON list with disease-phenotype association data and provenance.

---

### `get_gene_orthologs`

Find orthologous genes across species.

**Parameters:**
- `gene_id` (str, required): Query gene CURIE.
- `target_species` (str, optional): Target species name filter.
- `limit` (int, optional): Max results. Default: 20, max: 100.

**Returns:** JSON list with ortholog gene IDs, names, species, and provenance.

---

### `get_node_neighbors`

Get all direct neighbors of a node (one-hop traversal).

**Parameters:**
- `node_id` (str, required): Node CURIE ID.
- `relationship_type` (str, optional): Filter by edge type, e.g. `"biolink:has_phenotype"`.
- `limit` (int, optional): Max results. Default: 25, max: 100.

**Returns:** JSON list of neighboring nodes with relationship and category info.

---

### `get_pathway_genes`

Find genes associated with a biological pathway (Reactome).

**Parameters:**
- `pathway_name` (str, optional): Pathway name or partial match.
- `pathway_id` (str, optional): Reactome CURIE, e.g. `"REACT:R-HSA-5673001"`.
- `limit` (int, optional): Max results. Default: 50, max: 100.

**Returns:** JSON list of genes in the pathway with species and relationship info.

---

### `find_shared_phenotypes`

Find phenotypes shared between two entities (gene or disease comparison).

**Parameters:**
- `entity_id_1` (str, required): First entity CURIE (gene or disease).
- `entity_id_2` (str, required): Second entity CURIE (gene or disease).

**Returns:** JSON list of shared HPO phenotype terms.

---

### `get_gene_expression`

Find anatomical expression sites for a gene.

**Parameters:**
- `gene_id` (str, required): Gene CURIE.
- `anatomical_entity` (str, optional): Filter by anatomy name, e.g. `"brain"`.
- `limit` (int, optional): Max results. Default: 30, max: 100.

**Returns:** JSON list of expression sites with anatomy IDs and source.

---

### `get_data_sources`

List data sources integrated in the Monarch KG.

**Parameters:** None

**Returns:** JSON with live source edge counts (if available) and documented source list.

---

## CURIE Namespaces Reference

| Namespace | Entity Type | Example |
|---|---|---|
| `HGNC:` | Human genes | `HGNC:1100` (BRCA1) |
| `NCBIGene:` | NCBI gene IDs | `NCBIGene:672` (BRCA1) |
| `ENSEMBL:` | Ensembl gene IDs | `ENSEMBL:ENSG00000012048` |
| `MGI:` | Mouse genes | `MGI:109337` |
| `ZFIN:` | Zebrafish genes | `ZFIN:ZDB-GENE-990415-8` |
| `FB:` | Drosophila genes | `FB:FBgn0004907` |
| `WormBase:` | C. elegans genes | `WormBase:WBGene00000001` |
| `MONDO:` | Disease ontology | `MONDO:0007254` |
| `OMIM:` | OMIM disease IDs | `OMIM:114480` |
| `ORPHANET:` | Orphanet rare diseases | `ORPHANET:119` |
| `HP:` | HPO phenotype terms | `HP:0001250` (Seizure) |
| `GO:` | Gene Ontology terms | `GO:0006915` |
| `REACT:` | Reactome pathways | `REACT:R-HSA-5673001` |
| `UBERON:` | Anatomy terms | `UBERON:0000955` (brain) |
| `CHEBI:` | Chemical entities | `CHEBI:15422` (ATP) |
| `NCBITaxon:` | Taxonomy | `NCBITaxon:9606` (human) |
