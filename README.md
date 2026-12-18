# Sourdough Starter MCP Server

A local-first stdio MCP server for bakers to track sourdough starter feeds,
formulas, and bake outcomes across experiments.

Store feeds, formulas, and crumb notes as local JSON files; compute hydration
adjustments and schedule forecasts; export JSON/Markdown.

Optional configurable OpenAI-compatible endpoint (default Ollama) suggests
formula tweaks. No keys required.

**Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io/)** —
Copyright (c) 2026 Asdale Dynamics, LLC.

## Features

- **Feed tracking**: Record starter feedings with ratios, weights, flour types,
  water/ambient temperatures. Automatic hydration and inoculation % calculation.
- **Formula management**: Store baker's percentage formulas with feed references,
  scale to any flour weight.
- **Crumb notes**: Log bake experiments with process details (bulk/proof temps,
  times, methods) and scored outcomes (oven spring, crumb, crust, flavor).
- **Computed helpers**: Predict rise time, suggest fermentation temps for a
  target window, compute water adjustments for target hydration, forecast
  bake schedule timestamps.
- **Export**: JSON or Markdown export of all data.
- **LLM tweak suggestions**: Optional local Ollama (or any OpenAI-compatible
  endpoint) for formula improvement ideas — fully optional, no API keys.

## Quickstart

### Install (pipx recommended)

```bash
pipx install /path/to/sourdough-starter-mcp-server
# or from source:
pip install -e /path/to/sourdough-starter-mcp-server
```

### Run the server

```bash
# Default data directory: ~/.sourdough-mcp/
sourdough-mcp
```

### Configure in your MCP client

Add to your MCP client config (e.g., Claude Desktop `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "sourdough": {
      "command": "sourdough-mcp",
      "env": {
        "SOURDOUGH_DATA_DIR": "/path/to/your/baking-data",
        "SOURDOUGH_LLM_ENDPOINT": "http://localhost:11434/v1/chat/completions",
        "SOURDOUGH_LLM_MODEL": "llama3.2"
      }
    }
  }
}
```

### Example usage (via MCP tools)

```bash
# Record a 1:2:2 feed at 25 C water / 22 C ambient
# (Using MCP client or call directly via stdio)

# Scale a formula to 500g flour at 68% hydration
sourdough-mcp scale_recipe --flour_g 500 --water_pct 68

# Adjust hydration: have 325g water / 500g flour (65%), want 75%
sourdough-mcp adjust_hydration --current_water_g 325 --current_flour_g 500 --target_hydration_pct 75

# Predict rise time at 24 C with 20% inoculation
sourdough-mcp predict_rise --hydration_pct 68 --temp_c 24

# Forecast schedule: mix at 8:00, 4.5h bulk, 2h proof
sourdough-mcp forecast_schedule --mix_time "2026-01-20T08:00:00Z" --bulk_hours 4.5 --proof_hours 2

# Export all data as Markdown
sourdough-mcp export_data --format markdown
```

## Tools Reference

| Tool | Description |
|------|-------------|
| `record_feed` | Log a starter feeding with weights, ratio, temps |
| `list_feeds` | List recent feed records |
| `record_formula` | Create/update a formula (baker's %) |
| `list_formulas` | List all formulas |
| `scale_recipe` | Scale ingredient weights to flour weight |
| `adjust_hydration` | Compute water delta for target hydration |
| `forecast_schedule` | Compute timestamps for bake schedule |
| `predict_rise` | Predict rise time from hydration/temp/inoculation |
| `record_crumb_note` | Log a bake outcome with scores |
| `list_crumb_notes` | List bake outcomes, optionally by formula |
| `formula_stats` | Aggregate stats for a formula's bakes |
| `export_data` | Export all data as JSON or Markdown |
| `suggest_formula_tweak` | Ask LLM for formula improvement ideas |

## Data Storage

All data lives in local JSON files under `$SOURDOUGH_DATA_DIR` (default `~/.sourdough-mcp/`):

- `feeds.json` — feed records
- `formulas.json` — baker's percentage formulas
- `crumb_notes.json` — bake experiment outcomes

You own your data. No cloud, no accounts.

## LLM Tweak Suggestions (Optional)

Set `SOURDOUGH_LLM_ENDPOINT` to any OpenAI-compatible chat completions endpoint.
Defaults to `http://localhost:11434/v1/chat/completions` (Ollama).

```bash
# Start Ollama locally
ollama serve
ollama pull llama3.2

# Then in MCP client config:
SOURDOUGH_LLM_ENDPOINT=http://localhost:11434/v1/chat/completions
SOURDOUGH_LLM_MODEL=llama3.2
```

The server calls the endpoint with a structured prompt. If unavailable, it falls
back to a built-in heuristic suggestion.

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest -v

# Type-check (if mypy configured)
# mypy sourdough_mcp
```

## License

MIT License — see [LICENSE](LICENSE).

Copyright (c) 2026 Asdale Dynamics, LLC.