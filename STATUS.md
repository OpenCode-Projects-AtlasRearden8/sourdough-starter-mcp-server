# STATUS: sourdough-starter-mcp-server

## What was built

A local-first stdio MCP server for sourdough bakers to track starter feeds,
formulas, and bake outcomes across experiments.

### Core modules

- **`sourdough_mcp/feeds.py`** — Feed records with ratio, weights, flour type,
  water/ambient temps; auto hydration % and inoculation % calculation.
- **`sourdough_mcp/formulas.py`** — Baker's percentage formulas, scale to any
  flour weight, dedupe by name.
- **`sourdough_mcp/crumb_notes.py`** — Bake experiment log with process details
  (bulk/proof temp, time, method) and scored outcomes (1-5 scale: oven spring,
  crumb structure, crust color, flavor, overall). Aggregate stats per formula.
- **`sourdough_mcp/scheduling.py`** — Rise time prediction, fermentation temp
  suggestion for a target window, hydration adjustment computation, recipe
  scaling, bake schedule forecast timestamps.
- **`sourdough_mcp/server.py`** — MCP stdio server with 14 tools:
  `record_feed`, `list_feeds`, `record_formula`, `list_formulas`,
  `scale_recipe`, `adjust_hydration`, `forecast_schedule`, `predict_rise`,
  `record_crumb_note`, `list_crumb_notes`, `formula_stats`, `export_data`,
  `suggest_formula_tweak`. Optional LLM endpoint integration (default Ollama).
- **`sourdough_mcp/__main__.py`** — `python -m sourdough_mcp` entrypoint.
- **`sourdough_mcp/__init__.py`** — Package init with `__all__`.

### Data storage

All data lives in local JSON files under `$SOURDOUGH_DATA_DIR` (default
`~/.sourdough-mcp/`): `feeds.json`, `formulas.json`, `crumb_notes.json`. No
cloud, no accounts, data owned by the baker.

### Optional LLM integration

Set `SOURDOUGH_LLM_ENDPOINT` to any OpenAI-compatible chat completions endpoint
(e.g., `http://localhost:11434/v1/chat/completions` with Ollama). Set
`SOURDOUGH_LLM_MODEL` to choose the model. Fully optional — falls back to a
built-in heuristic if the endpoint is unavailable.

## How to run

```bash
# From the project root
pip install -e .

# Start the server (default data dir: ~/.sourdough-mcp/)
sourdough-mcp
```

Or run via Python:

```bash
python -m sourdough_mcp
```

### Client integration

Add to your MCP client config (e.g., Claude Desktop `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "sourdough": {
      "command": "sourdough-mcp",
      "env": {
        "SOURDOUGH_DATA_DIR": "/path/to/baking-data",
        "SOURDOUGH_LLM_ENDPOINT": "http://localhost:11434/v1/chat/completions",
        "SOURDOUGH_LLM_MODEL": "llama3.2"
      }
    }
  }
}
```

## Verification results

- **Tests**: All 14 schema and integration tests pass (`pytest -v`)
- **Server init**: MCP stdio initialization successful
- **Tool calls**: All 14 tools verified via stdio (record_feed, adjust_hydration,
  scale_recipe, export_data, etc.)
- **Data roundtrip**: Feed/Formula/CrumbNote load/save via JSON verified

## Known gaps

- No web UI — CLI/stdio only
- LLM endpoint requires local Ollama or compatible server for formula tweak
  suggestions; works as standalone hydration/forecast calculator without it
- No GUI configurability for data directory at runtime (set via env var or
  default `~/.sourdough-mcp/`)
- Rise prediction and temp-suggestion formulas are simple heuristics — bakers
  should track actual results in crumb notes and adjust from there
- Markdown export is summary-level; full detail export is JSON
- No backup/merge utilities for the JSON data files