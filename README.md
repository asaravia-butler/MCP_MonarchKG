# MCP Monarch KG Server

[![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD%203--Clause-blue.svg)](https://opensource.org/licenses/BSD-3-Clause)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Model Context Protocol](https://img.shields.io/badge/MCP-Compatible-green.svg)](https://modelcontextprotocol.io/)

A [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server that enables natural language querying of the [Monarch Initiative Knowledge Graph (Monarch KG)](https://monarchinitiative.org/kg). This server converts natural language questions into [Cypher](https://neo4j.com/product/cypher-graph-query-language) queries and executes them against the Monarch KG Neo4j database.

## About the Monarch Initiative Knowledge Graph

The [Monarch KG](https://monarchinitiative.org/kg) is an open, biomedical knowledge graph developed by the [Monarch Initiative](https://monarchinitiative.org/), integrating data from 33+ heterogeneous data sources. It follows the [Biolink Model](https://biolink.github.io/biolink-model/) schema and is hosted on Neo4j.

### What's in the Monarch KG?

**Node Categories (Biolink Model)**
| Category | Description | Key ID Namespaces |
|---|---|---|
| `biolink:Gene` | Genes across species | HGNC, NCBIGene, ENSEMBL, FlyBase, WormBase |
| `biolink:Disease` | Diseases and disorders | MONDO, OMIM, ORPHANET |
| `biolink:PhenotypicFeature` | Clinical phenotypes | HP (Human Phenotype Ontology) |
| `biolink:BiologicalProcess` | GO biological processes | GO |
| `biolink:MolecularActivity` | GO molecular functions | GO |
| `biolink:AnatomicalEntity` | Anatomical structures | UBERON |
| `biolink:ChemicalEntity` | Chemical compounds | CHEBI |
| `biolink:Pathway` | Biological pathways | REACT (Reactome) |
| `biolink:SequenceVariant` | Genetic variants | dbSNP, ClinVar |

**Key Edge Predicates**
- `biolink:gene_associated_with_condition` — gene-disease links
- `biolink:has_phenotype` — entity-phenotype links
- `biolink:subclass_of` — ontology hierarchies
- `biolink:orthologous_to` — cross-species gene conservation
- `biolink:part_of` — anatomical/GO part-of relationships
- `biolink:causes` / `biolink:contributes_to` — causality
- `biolink:expressed_in` — gene expression in anatomical sites
- `biolink:enables` — molecular activities enabled by genes
- `biolink:interacts_with` — protein/gene interactions
- `biolink:participates_in` — gene participation in pathways

**Data Sources (33+ integrated)**

| Source | Data Type |
|---|---|
| [Alliance of Genome Resources](https://www.alliancegenome.org) | Model organism gene annotations |
| [BGee](https://bgee.org) | Gene expression across tissues/species |
| [BioGRID](https://thebiogrid.org) | Protein & genetic interactions |
| [CTD](http://ctdbase.org) | Chemical-gene-disease relationships |
| [Gene Ontology (GO)](https://geneontology.org) | Functional gene annotations |
| [HGNC](https://www.genenames.org) | Human gene nomenclature |
| [HPOA](https://hpo.jax.org) | HPO disease/gene-phenotype annotations |
| [NCBI Gene](https://www.ncbi.nlm.nih.gov/gene) | Cross-species gene information |
| [Panther](https://www.pantherdb.org) | Gene function & orthology |
| [PomBase](https://www.pombase.org) | S. pombe gene annotations |
| [Reactome](https://reactome.org) | Biological pathways |
| [STRING](https://string-db.org) | Protein interaction networks |
| [ZFIN](https://zfin.org) | Zebrafish gene & phenotype data |
| + 20 more | Various biomedical databases |

**Ontologies integrated into the semantic layer (PHENIO)**
- HPO (Human Phenotype Ontology)
- MONDO (Monarch Disease Ontology)
- Uberon (multi-species anatomy)
- CHEBI (chemical entities)
- NCBITaxon (taxonomy)
- Gene Ontology (GO)
- UPHENO (Unified Phenotype Ontology)
- GENO (Genotype Ontology)

### How the Monarch KG is Built

The Monarch KG is built using the [Monarch Ingest](https://monarch-initiative.github.io/monarch-ingest/) pipeline, which uses [Koza](https://koza.monarchinitiative.org/) (Python ETL tool) to transform each data source into [KGX](https://github.com/biolink/kgx)-formatted files conforming to the Biolink Model. These are merged and loaded into Neo4j. The semantic layer (ontologies) is integrated via [PHENIO](https://github.com/monarch-initiative/phenio).

---

## Features

- **Natural Language Querying** — Ask questions in plain English; the AI generates Cypher queries
- **10 Specialized Tools** — Purpose-built tools for genes, diseases, phenotypes, orthologs, pathways, and more
- **General Cypher Tool** — Execute any read-only Cypher query directly
- **Schema Discovery** — Automatically explore node labels and relationship types
- **Safety Guards** — Write operations are blocked; result limits enforced
- **Dual Mode** — Connect to the hosted Monarch KG or a local Neo4j instance
- **Works with Claude Desktop & VS Code** — Standard MCP stdio transport

---

## Prerequisites

- **Python 3.10+**
- **[uv](https://docs.astral.sh/uv/)** package manager (recommended)
- **Claude Desktop** (Pro/Max) or **VS Code** with GitHub Copilot

---

## Installation

### Option 1: Install from PyPI (Recommended — Hosted KG)

Once published to PyPI, use `uvx` for zero-install execution:

```bash
# No installation needed — uvx handles it automatically
# Just add the config to Claude Desktop (see Configuration section below)
```

### Option 2: Install from Source (Development / Local KG)

```bash
git clone https://github.com/asaravia-butler/MCP_MonarchKG.git
cd MCP_MonarchKG
uv sync
```

---

## Configuration

### Claude Desktop

Add to your `claude_desktop_config.json`:

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`  
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`  
**Linux:** `~/.config/claude/claude_desktop_config.json`

#### Option A: Hosted Monarch KG (Recommended — No Setup Required)

```json
{
  "mcpServers": {
    "monarch": {
      "command": "uvx",
      "args": [
        "mcp-monarchkg"
      ],
      "env": {
        "NEO4J_URI": "neo4j+s://neo4j.monarchinitiative.org:7687",
        "NEO4J_USERNAME": "",
        "NEO4J_PASSWORD": "",
        "NEO4J_DATABASE": "neo4j",
        "INSTRUCTIONS": "Query the Monarch KG, a biomedical knowledge graph integrating genes, sequence variants, diseases, phenotypes, biological processes, molecular activities, anatomical entities, chemical entities, and their complex relationships such as gene-disease associations, genetic variants linked to phenotypes, gene expression patterns, protein interactions, and pathway information. The graph follows the Biolink Model schema and is stored in Neo4j. Data sources include Alliance, BGee, BioGRID, CTD, GO, HPOA, NCBI, Panther, Reactome, STRING, ZFIN, and 33+ others."
      }
    }
  }
}
```

> **Note:** The Monarch KG public Neo4j endpoint does not require authentication. Leave `NEO4J_USERNAME` and `NEO4J_PASSWORD` empty.

#### Option B: Local Monarch KG

First, set up a local Monarch KG Neo4j instance (see [Local Setup Guide](docs/local_setup.md)), then:

```json
{
  "mcpServers": {
    "monarch-local": {
      "command": "uvx",
      "args": [
        "mcp-monarchkg"
      ],
      "env": {
        "NEO4J_URI": "neo4j://localhost:7687",
        "NEO4J_USERNAME": "neo4j",
        "NEO4J_PASSWORD": "your_password_here",
        "NEO4J_DATABASE": "neo4j",
        "INSTRUCTIONS": "Query the local Monarch KG Neo4j instance containing biomedical knowledge including genes, diseases, phenotypes, pathways, and their relationships following the Biolink Model."
      }
    }
  }
}
```

#### Option C: Local Development (Testing Code Changes)

```json
{
  "mcpServers": {
    "monarch-dev": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/absolute/path/to/MCP_MonarchKG",
        "mcp-monarchkg"
      ],
      "env": {
        "NEO4J_URI": "neo4j+s://neo4j.monarchinitiative.org:7687",
        "NEO4J_USERNAME": "",
        "NEO4J_PASSWORD": "",
        "NEO4J_DATABASE": "neo4j",
        "INSTRUCTIONS": "Query the Monarch KG biomedical knowledge graph."
      }
    }
  }
}
```

> **Important:** Replace `/absolute/path/to/MCP_MonarchKG` with the actual path where you cloned the repository.

After editing the config, **fully quit and restart Claude Desktop**.

### VS Code (GitHub Copilot)

Add to your VS Code `settings.json`:

```json
{
  "mcp": {
    "servers": {
      "monarch": {
        "type": "stdio",
        "command": "uvx",
        "args": ["mcp-monarchkg"],
        "env": {
          "NEO4J_URI": "neo4j+s://neo4j.monarchinitiative.org:7687",
          "NEO4J_USERNAME": "",
          "NEO4J_PASSWORD": "",
          "NEO4J_DATABASE": "neo4j"
        }
      }
    }
  }
}
```

---

## Available Tools

| Tool | Description |
|---|---|
| `get_schema_overview` | List all node labels, relationship types, and schema info |
| `cypher_query` | Execute any read-only Cypher query with custom parameters |
| `find_genes` | Search genes by name, symbol, or ID; filter by species |
| `find_diseases` | Search diseases by name or MONDO/OMIM/ORPHANET ID |
| `find_phenotypes` | Search HPO phenotype terms by name or HP ID |
| `get_node_by_id` | Get all properties for any node by CURIE ID |
| `get_gene_disease_associations` | Find gene↔disease associations with provenance |
| `get_gene_phenotype_associations` | Find gene↔phenotype associations |
| `get_disease_phenotype_associations` | Find disease↔phenotype associations |
| `get_gene_orthologs` | Find cross-species gene orthologs |
| `get_node_neighbors` | Get all direct neighbors of any node |
| `get_pathway_genes` | Find genes in a Reactome pathway |
| `find_shared_phenotypes` | Find phenotypes shared between two entities |
| `get_gene_expression` | Find anatomical expression sites for a gene |
| `get_data_sources` | List data sources integrated in the Monarch KG |

---

## Example Natural Language Queries

Once configured in Claude Desktop, you can ask questions like:

**Gene-Disease:**
- "What diseases are associated with the BRCA1 gene in the Monarch KG?"
- "Find genes associated with Marfan syndrome in @monarch"
- "Show me all genes linked to MONDO:0007254"

**Phenotypes:**
- "What phenotypes are associated with cystic fibrosis?"
- "Find HPO terms related to seizures"
- "What diseases present with the phenotype HP:0001250?"

**Cross-Species:**
- "Find mouse orthologs of the human BRCA2 gene"
- "What zebrafish genes are orthologous to TP53?"

**Pathways:**
- "Which genes participate in the MAPK signaling pathway?"
- "Find genes in the apoptosis pathway"

**Exploration:**
- "Show me all nodes connected to HGNC:1100"
- "What is the schema of the Monarch KG?"
- "List all data sources in the Monarch KG"

**Comparative:**
- "Find phenotypes shared between BRCA1 and BRCA2"
- "Compare the phenotype profiles of two diseases"

**Expression:**
- "Where is HGNC:1100 expressed in the body?"
- "Find genes expressed in the brain"

---

## Local Monarch KG Setup

See [docs/local_setup.md](docs/local_setup.md) for complete instructions on setting up a local Monarch KG Neo4j instance using Docker.

**Quick overview:**

```bash
# Download the Monarch KG Neo4j dump
curl -LO https://data.monarchinitiative.org/monarch-kg-dev/latest/monarch-kg.neo4j.dump

# Set up using the official monarch-neo4j Docker image
git clone https://github.com/monarch-initiative/monarch-neo4j.git
cd monarch-neo4j
# Follow instructions in the monarch-neo4j README
```

---

## Development

### Setup

```bash
git clone https://github.com/asaravia-butler/MCP_MonarchKG.git
cd MCP_MonarchKG
uv sync --dev
```

### Running Tests

```bash
uv run pytest
```

### Code Formatting

```bash
uv run black src/
uv run ruff check src/
```

### Testing with MCP Inspector

```bash
uv run mcp dev src/mcp_monarchkg/server.py
```

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `NEO4J_URI` | `neo4j+s://neo4j.monarchinitiative.org:7687` | Neo4j connection URI |
| `NEO4J_USERNAME` | `` (empty) | Neo4j username (empty for public endpoint) |
| `NEO4J_PASSWORD` | `` (empty) | Neo4j password (empty for public endpoint) |
| `NEO4J_DATABASE` | `neo4j` | Neo4j database name |
| `INSTRUCTIONS` | (built-in) | Custom instructions for the AI |
| `MAX_QUERY_RESULTS` | `100` | Maximum rows returned per query |

---

## Troubleshooting

**MCP server not appearing in Claude Desktop:**
- Fully quit Claude Desktop (not just close the window) and restart
- Check JSON syntax in your config (no trailing commas)
- Verify `uvx` is in your PATH: `which uvx`

**Connection errors:**
- The hosted endpoint (`neo4j+s://neo4j.monarchinitiative.org:7687`) may have occasional downtime
- For reliable access, set up a [local instance](docs/local_setup.md)
- Check Monarch status at [monarchinitiative.org](https://monarchinitiative.org)

**Empty query results:**
- The Monarch KG uses Biolink Model labels like `biolink:Gene` (with colon)
- In Neo4j Cypher, colons in labels need backticks: `` MATCH (n:`biolink:Gene`) ``
- Use `get_schema_overview` to discover exact label names in your instance
- Use `any(lbl IN labels(n) WHERE lbl CONTAINS 'Gene')` for robust label matching

**Performance issues:**
- Always include `LIMIT` in Cypher queries
- Use specific CURIE IDs rather than fuzzy text matches when possible
- Complex traversal queries may take 5-30 seconds on the hosted endpoint

---

## Citation

### Cite the Monarch Initiative

If you use data from the Monarch KG in your research, please cite:

```bibtex
@article{putman2024monarch,
  title={The Monarch Initiative in 2024: an analytic platform integrating
         phenotypes, genes and diseases across species},
  author={Putman, Tim E and Schaper, Kevin and Matentzoglu, Nicolas and
          Rubinetti, Vincent P and Alquaddoomi, Faisal S and Cox, Corey and
          Caufield, J Harry and Elsarboukh, Glass and Gehrke, Sarah and
          Hegde, Harshad and Reese, Justin T and others},
  journal={Nucleic Acids Research},
  volume={52},
  number={D1},
  pages={D938--D949},
  year={2024},
  doi={10.1093/nar/gkad1082},
  publisher={Oxford University Press}
}
```

### Cite this MCP Server

```bibtex
@software{mcp_monarchkg,
  title={MCP Monarch KG Server: A Model Context Protocol server for the
         Monarch Initiative Knowledge Graph},
  author={Amanda M. Saravia-Butler},
  year={2026},
  url={https://github.com/asaravia-butler/MCP_MonarchKG}
}
```

### Related Citations

The Monarch KG is built on these key resources — please also cite them when relevant:

- **Biolink Model:** Unni DR et al. (2022). [Biolink Model: A Universal Schema for Knowledge Graphs in Clinical, Biomedical, and Translational Science](https://doi.org/10.1111/cts.13302). *Clinical and Translational Science*, 15, 1848-1855.
- **HPO:** Köhler S et al. (2021). [The Human Phenotype Ontology in 2021](https://doi.org/10.1093/nar/gkaa1043). *Nucleic Acids Research*, 49, D1207-D1217.
- **MONDO:** Shefchek KA et al. (2020). [The Monarch Initiative in 2019](https://doi.org/10.1093/nar/gkz997). *Nucleic Acids Research*, 48, D704-D715.

---

## License

This project is licensed under the BSD 3-Clause License. See the [LICENSE](LICENSE) file for details.

The Monarch KG data is publicly available under terms specified by the Monarch Initiative. See [monarchinitiative.org](https://monarchinitiative.org) for data licensing details.

---

## Links

- [Monarch Initiative](https://monarchinitiative.org)
- [Monarch KG About Page](https://monarchinitiative.org/kg/about)
- [Monarch KG Data Download](https://data.monarchinitiative.org/monarch-kg-dev/latest/)
- [Monarch KG Neo4j (Public)](https://neo4j.monarchinitiative.org)
- [Monarch Ingest Documentation](https://monarch-initiative.github.io/monarch-ingest/)
- [Biolink Model](https://biolink.github.io/biolink-model/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [monarch-neo4j Docker Setup](https://github.com/monarch-initiative/monarch-neo4j)

---

*For issues, questions, or contributions, please visit the [GitHub repository](https://github.com/asaravia-butler/MCP_MonarchKG).*
