# Local Monarch KG Setup Guide

This guide explains how to set up a local Monarch KG Neo4j instance using Docker.
A local instance is useful for development, offline access, or when the hosted
endpoint is unavailable.

## Prerequisites

- [Docker](https://www.docker.com/get-started) and Docker Compose installed
- At least 16 GB free disk space
- At least 8 GB RAM recommended

## Step 1: Download the Monarch KG Neo4j Dump

The Monarch KG provides a pre-built Neo4j database dump:

```bash
# Create a directory for the dump
mkdir -p monarch-kg-local/dumps
cd monarch-kg-local

# Download the latest dump (~2-4 GB)
curl -L -o dumps/monarch-kg.neo4j.dump \
  https://data.monarchinitiative.org/monarch-kg-dev/latest/monarch-kg.neo4j.dump

# Alternative: check for specific release versions at:
# https://data.monarchinitiative.org/monarch-kg/
```

## Step 2: Set Up Using monarch-neo4j Docker

The Monarch Initiative provides an official Docker configuration:

```bash
# Clone the monarch-neo4j repository
git clone https://github.com/monarch-initiative/monarch-neo4j.git
cd monarch-neo4j

# Copy your downloaded dump into the dumps/ directory
cp ../monarch-kg-local/dumps/monarch-kg.neo4j.dump dumps/

# Copy the environment template
cp dot_env_template .env

# Edit .env to enable initial data loading:
# Uncomment: DO_LOAD=1
nano .env

# Copy Neo4j configuration
cp neo4j/conf/neo4j.conf-template neo4j/conf/neo4j.conf

# Start the Docker container (this will load the dump on first run)
docker compose up -d

# Check logs
docker compose logs -f
```

The Neo4j browser will be available at: http://localhost:7474

> **Note:** Comment out `DO_LOAD=1` in `.env` after first successful start
> to prevent reloading on subsequent restarts.

## Step 3: Configure MCP Server for Local Access

In your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "monarch-local": {
      "command": "uvx",
      "args": ["mcp-monarchkg"],
      "env": {
        "NEO4J_URI": "neo4j://localhost:7687",
        "NEO4J_USERNAME": "neo4j",
        "NEO4J_PASSWORD": "your_password_here",
        "NEO4J_DATABASE": "neo4j",
        "INSTRUCTIONS": "Query the local Monarch KG Neo4j instance."
      }
    }
  }
}
```

> **First-time password:** On first access to the Neo4j browser at
> http://localhost:7474, log in with `neo4j`/`neo4j` and set a new password.
> Use that password in your MCP config.

## Step 4: Verify the Local Instance

Open Neo4j Browser at http://localhost:7474 and run:

```cypher
// Check total node count
MATCH (n) RETURN count(n) AS total_nodes

// Check node categories
CALL db.labels() YIELD label RETURN label ORDER BY label

// Check relationship types
CALL db.relationshipTypes() YIELD relationshipType
RETURN relationshipType ORDER BY relationshipType

// Sample some genes
MATCH (n)
WHERE any(lbl IN labels(n) WHERE lbl CONTAINS 'Gene')
RETURN n.id, n.name, n.in_taxon_label
LIMIT 10
```

## Manual Neo4j Setup (Alternative)

If you prefer to use your own Neo4j 5.x installation:

```bash
# Load the dump into a fresh Neo4j database
neo4j-admin database load neo4j \
  --from-path=/path/to/monarch-kg.neo4j.dump \
  --overwrite-destination

# Start Neo4j
neo4j start
```

## Data Download Links

| File | Size | URL |
|---|---|---|
| Neo4j dump | ~2-4 GB | https://data.monarchinitiative.org/monarch-kg-dev/latest/monarch-kg.neo4j.dump |
| KGX TSV tar.gz | ~1-2 GB | https://data.monarchinitiative.org/monarch-kg-dev/latest/monarch-kg.tar.gz |
| SQLite DB | ~1 GB | https://data.monarchinitiative.org/monarch-kg-dev/latest/monarch-kg.db.gz |
| Solr archive | ~1 GB | https://data.monarchinitiative.org/monarch-kg-dev/latest/solr.tar.gz |

## Troubleshooting

**"Authentication failed":** Check that the password in your `.env` and MCP
config match the password you set in the Neo4j browser.

**Container won't start:** Ensure port 7687 and 7474 are not in use by another
service. Check with: `lsof -i :7687`

**Out of memory:** Increase Docker's memory allocation (at least 8GB recommended
for Monarch KG). In Docker Desktop: Settings → Resources → Memory.

**Dump loading takes too long:** The initial load can take 10-30 minutes
depending on your hardware. Monitor with: `docker compose logs -f`
