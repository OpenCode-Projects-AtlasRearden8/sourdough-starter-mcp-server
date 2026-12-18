"""MCP server entrypoint: tools and resources for sourdough tracking."""

from __future__ import annotations

from typing import Any
import datetime as dt
import json
import os

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from .feeds import Feed, FeedStore
from .formulas import Formula, FormulaStore
from .crumb_notes import CrumbNote, CrumbNoteStore
from . import scheduling

APP_NAME = "sourdough-starter-mcp"
DEFAULT_DATA_DIR = os.path.join(os.path.expanduser("~"), ".sourdough-mcp")


def _store(data_dir: str):
    return {
        "feeds": FeedStore(data_dir),
        "formulas": FormulaStore(data_dir),
        "crumb": CrumbNoteStore(data_dir),
    }


def _iso_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


TOOLS: dict[str, Tool] = {
    "record_feed": Tool(
        name="record_feed",
        description="Record a starter feeding event with ratio, temps, and weights.",
        inputSchema={
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "Unique id for this feed record."},
                "timestamp": {"type": "string", "description": "ISO 8601 timestamp; defaults to now."},
                "ratio": {"type": "string", "description": "Feeding ratio like '1:2:2'."},
                "starter_weight_g": {"type": "number"},
                "flour_weight_g": {"type": "number"},
                "water_weight_g": {"type": "number"},
                "flour_type": {"type": "string"},
                "water_temp_c": {"type": "number"},
                "ambient_temp_c": {"type": "number"},
                "notes": {"type": "string"},
            },
            "required": ["id", "ratio", "starter_weight_g", "flour_weight_g",
                         "water_weight_g", "flour_type", "water_temp_c", "ambient_temp_c"],
        },
    ),
    "list_feeds": Tool(
        name="list_feeds",
        description="List recent feed records.",
        inputSchema={
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "default": 20},
            },
        },
    ),
    "record_formula": Tool(
        name="record_formula",
        description="Record or update a sourdough formula (baker's percentages).",
        inputSchema={
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "feeds": {"type": "array", "items": {"type": "string"}},
                "total_flour_pct": {"type": "number", "default": 100.0},
                "water_pct": {"type": "number", "default": 65.0},
                "salt_pct": {"type": "number", "default": 2.0},
                "starter_pct": {"type": "number", "default": 20.0},
                "other_ingredients": {"type": "object"},
                "notes": {"type": "string"},
            },
            "required": ["id", "name"],
        },
    ),
    "list_formulas": Tool(
        name="list_formulas",
        description="List all formulas.",
        inputSchema={"type": "object", "properties": {}},
    ),
    "scale_recipe": Tool(
        name="scale_recipe",
        description="Scale a formula's ingredient weights to a flour weight.",
        inputSchema={
            "type": "object",
            "properties": {
                "flour_g": {"type": "number"},
                "water_pct": {"type": "number", "default": 65.0},
                "salt_pct": {"type": "number", "default": 2.0},
                "starter_pct": {"type": "number", "default": 20.0},
            },
            "required": ["flour_g"],
        },
    ),
    "adjust_hydration": Tool(
        name="adjust_hydration",
        description="Compute water delta to reach a target hydration.",
        inputSchema={
            "type": "object",
            "properties": {
                "current_water_g": {"type": "number"},
                "current_flour_g": {"type": "number"},
                "target_hydration_pct": {"type": "number"},
            },
            "required": ["current_water_g", "current_flour_g", "target_hydration_pct"],
        },
    ),
    "forecast_schedule": Tool(
        name="forecast_schedule",
        description="Forecast a bake schedule from mix time.",
        inputSchema={
            "type": "object",
            "properties": {
                "mix_time": {"type": "string", "description": "ISO 8601 mix start time"},
                "bulk_hours": {"type": "number"},
                "proof_hours": {"type": "number"},
            },
            "required": ["mix_time", "bulk_hours", "proof_hours"],
        },
    ),
    "predict_rise": Tool(
        name="predict_rise",
        description="Predict rise time in hours from hydration, temp, inoculation.",
        inputSchema={
            "type": "object",
            "properties": {
                "hydration_pct": {"type": "number"},
                "temp_c": {"type": "number"},
                "inoculation_pct": {"type": "number", "default": 20.0},
            },
            "required": ["hydration_pct", "temp_c"],
        },
    ),
    "record_crumb_note": Tool(
        name="record_crumb_note",
        description="Record a bake experiment outcome.",
        inputSchema={
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "timestamp": {"type": "string"},
                "formula_id": {"type": "string"},
                "formula_name": {"type": "string"},
                "bulk_ferment_hours": {"type": "number"},
                "bulk_ferment_temp_c": {"type": "number"},
                "proof_hours": {"type": "number"},
                "proof_temp_c": {"type": "number"},
                "proof_method": {"type": "string"},
                "bake_temp_c": {"type": "number"},
                "bake_time_min": {"type": "integer"},
                "steam": {"type": "boolean"},
                "oven_spring": {"type": "integer", "minimum": 1, "maximum": 5},
                "crumb_structure": {"type": "integer", "minimum": 1, "maximum": 5},
                "crust_color": {"type": "integer", "minimum": 1, "maximum": 5},
                "flavor": {"type": "integer", "minimum": 1, "maximum": 5},
                "overall_score": {"type": "integer", "minimum": 1, "maximum": 5},
                "crumb_shot_path": {"type": "string"},
                "notes": {"type": "string"},
            },
            "required": ["id", "formula_id", "formula_name", "bulk_ferment_hours",
                         "bulk_ferment_temp_c", "proof_hours", "proof_temp_c",
                         "proof_method", "bake_temp_c", "bake_time_min", "steam",
                         "oven_spring", "crumb_structure", "crust_color",
                         "flavor", "overall_score"],
        },
    ),
    "list_crumb_notes": Tool(
        name="list_crumb_notes",
        description="List crumb notes, optionally filtered by formula.",
        inputSchema={
            "type": "object",
            "properties": {
                "formula_id": {"type": "string"},
                "limit": {"type": "integer", "default": 20},
            },
        },
    ),
    "formula_stats": Tool(
        name="formula_stats",
        description="Aggregate bake stats for a formula.",
        inputSchema={
            "type": "object",
            "properties": {"formula_id": {"type": "string"}},
            "required": ["formula_id"],
        },
    ),
    "export_data": Tool(
        name="export_data",
        description="Export all stored data as JSON or Markdown.",
        inputSchema={
            "type": "object",
            "properties": {
                "format": {"type": "string", "enum": ["json", "markdown"], "default": "json"},
            },
        },
    ),
    "suggest_formula_tweak": Tool(
        name="suggest_formula_tweak",
        description="Ask the configured LLM endpoint (Ollama by default) for formula tweak suggestions.",
        inputSchema={
            "type": "object",
            "properties": {
                "formula_id": {"type": "string"},
                "context": {"type": "string", "description": "Optional extra context for the suggestion."},
            },
            "required": ["formula_id"],
        },
    ),
}


def _text(payload: Any) -> list[TextContent]:
    return [TextContent(type="text", text=json.dumps(payload, indent=2))]


async def list_tools_handler(context=None, params=None):
    return [TOOLS[name] for name in TOOLS]


async def call_tool_handler(context=None, params=None):
    name = params.name
    arguments = params.arguments or {}
    data_dir = os.environ.get("SOURDOUGH_DATA_DIR", DEFAULT_DATA_DIR)
    os.makedirs(data_dir, exist_ok=True)
    stores = _store(data_dir)

    if name == "record_feed":
        feed = Feed(
            id=arguments["id"],
            timestamp=arguments.get("timestamp") or _iso_now(),
            ratio=arguments["ratio"],
            starter_weight_g=float(arguments["starter_weight_g"]),
            flour_weight_g=float(arguments["flour_weight_g"]),
            water_weight_g=float(arguments["water_weight_g"]),
            flour_type=arguments["flour_type"],
            water_temp_c=float(arguments["water_temp_c"]),
            ambient_temp_c=float(arguments["ambient_temp_c"]),
            notes=arguments.get("notes"),
        )
        stores["feeds"].add(feed)
        return _text(feed.to_dict())

    if name == "list_feeds":
        feeds = stores["feeds"].list_recent(limit=int(arguments.get("limit", 20)))
        return _text([f.to_dict() for f in feeds])

    if name == "record_formula":
        formula = Formula(
            id=arguments["id"],
            name=arguments["name"],
            description=arguments.get("description"),
            feeds=arguments.get("feeds", []),
            total_flour_pct=float(arguments.get("total_flour_pct", 100.0)),
            water_pct=float(arguments.get("water_pct", 65.0)),
            salt_pct=float(arguments.get("salt_pct", 2.0)),
            starter_pct=float(arguments.get("starter_pct", 20.0)),
            other_ingredients=arguments.get("other_ingredients", {}),
            notes=arguments.get("notes"),
        )
        stores["formulas"].add(formula)
        return _text(formula.to_dict())

    if name == "list_formulas":
        formulas = stores["formulas"].list_all()
        return _text([f.to_dict() for f in formulas])

    if name == "scale_recipe":
        result = scheduling.scale_recipe(
            float(arguments["flour_g"]),
            float(arguments.get("water_pct", 65.0)),
            float(arguments.get("salt_pct", 2.0)),
            float(arguments.get("starter_pct", 20.0)),
        )
        return _text(result)

    if name == "adjust_hydration":
        result = scheduling.adjust_hydration(
            float(arguments["current_water_g"]),
            float(arguments["current_flour_g"]),
            float(arguments["target_hydration_pct"]),
        )
        return _text(result)

    if name == "forecast_schedule":
        result = scheduling.schedule_forecast(
            arguments["mix_time"],
            float(arguments["bulk_hours"]),
            float(arguments["proof_hours"]),
        )
        return _text(result)

    if name == "predict_rise":
        hours = scheduling.predict_rise_time(
            float(arguments["hydration_pct"]),
            float(arguments["temp_c"]),
            float(arguments.get("inoculation_pct", 20.0)),
        )
        return _text({"predicted_rise_hours": hours})

    if name == "record_crumb_note":
        note = CrumbNote(
            id=arguments["id"],
            timestamp=arguments.get("timestamp") or _iso_now(),
            formula_id=arguments["formula_id"],
            formula_name=arguments["formula_name"],
            bulk_ferment_hours=float(arguments["bulk_ferment_hours"]),
            bulk_ferment_temp_c=float(arguments["bulk_ferment_temp_c"]),
            proof_hours=float(arguments["proof_hours"]),
            proof_temp_c=float(arguments["proof_temp_c"]),
            proof_method=arguments["proof_method"],
            bake_temp_c=float(arguments["bake_temp_c"]),
            bake_time_min=int(arguments["bake_time_min"]),
            steam=bool(arguments["steam"]),
            oven_spring=int(arguments["oven_spring"]),
            crumb_structure=int(arguments["crumb_structure"]),
            crust_color=int(arguments["crust_color"]),
            flavor=int(arguments["flavor"]),
            overall_score=int(arguments["overall_score"]),
            crumb_shot_path=arguments.get("crumb_shot_path"),
            notes=arguments.get("notes"),
        )
        stores["crumb"].add(note)
        return _text(note.to_dict())

    if name == "list_crumb_notes":
        formula_id = arguments.get("formula_id")
        if formula_id:
            notes = stores["crumb"].list_by_formula(formula_id)
        else:
            notes = stores["crumb"].list_recent(limit=int(arguments.get("limit", 20)))
        return _text([n.to_dict() for n in notes])

    if name == "formula_stats":
        stats = stores["crumb"].stats_for_formula(arguments["formula_id"])
        return _text(stats)

    if name == "export_data":
        fmt = arguments.get("format", "json")
        exports = {
            "feeds": [f.to_dict() for f in stores["feeds"].load()],
            "formulas": [f.to_dict() for f in stores["formulas"].load()],
            "crumb_notes": [n.to_dict() for n in stores["crumb"].load()],
            "exported_at": _iso_now(),
        }
        if fmt == "markdown":
            lines = ["# Sourdough Starter Data Export\n"]
            lines.append(f"Exported at: {exports['exported_at']}\n")
            lines.append("## Feeds\n")
            for f in exports["feeds"]:
                lines.append(f"- {f['timestamp']}: {f['ratio']}, {f['flour_weight_g']}g flour, "
                             f"{f['water_weight_g']}g water, hydration {f['hydration_pct']}%.")
            lines.append("\n## Formulas\n")
            for f in exports["formulas"]:
                lines.append(f"- {f['name']}: {f['water_pct']}% water, {f['salt_pct']}% salt, "
                             f"{f['starter_pct']}% starter.")
            lines.append("\n## Crumb Notes\n")
            for n in exports["crumb_notes"]:
                lines.append(f"- {n['timestamp']}: {n['formula_name']}, score {n['overall_score']}/5.")
            return [TextContent(type="text", text="\n".join(lines))]
        return _text(exports)

    if name == "suggest_formula_tweak":
        formula = stores["formulas"].get(arguments["formula_id"])
        if not formula:
            return _text({"error": "formula not found"})
        context = arguments.get("context", "")
        endpoint = os.environ.get("SOURDOUGH_LLM_ENDPOINT",
                                  "http://localhost:11434/v1/chat/completions")
        model = os.environ.get("SOURDOUGH_LLM_MODEL", "llama3.2")
        system = ("You are a helpful sourdough baking assistant. Give short, practical "
                  "formula tweak suggestions in plain English. Never give medical advice.")
        prompt = (f"Formula: {formula.name}. Baker's %: water {formula.water_pct}%, "
                  f"salt {formula.salt_pct}%, starter {formula.starter_pct}%.\n"
                  f"Context: {context}\nSuggest 1-2 concrete tweaks with reasoning.")
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.4,
        }
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(endpoint, json=payload)
                resp.raise_for_status()
                data = resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        except Exception as exc:  # LLM is optional — degrade gracefully
            content = (f"LLM suggestion unavailable ({exc}). Manual suggestion: if your bake "
                       f"was dense, try raising hydration 2-3% or bulk temp 1-2 C; if it "
                       f"over-proofed, cut bulk time or lower the starter %.")
        result = {
            "formula": formula.name,
            "current": {
                "water_pct": formula.water_pct,
                "salt_pct": formula.salt_pct,
                "starter_pct": formula.starter_pct,
            },
            "suggestion": content,
            "endpoint": endpoint,
            "model": model,
        }
        return _text(result)

    raise ValueError(f"Unknown tool: {name}")


server = Server(
    APP_NAME,
    instructions=("Local-first stdio MCP server for sourdough starter tracking. "
                  "Store feeds, formulas, and crumb notes as local JSON files; "
                  "compute hydration adjustments and schedule forecasts; export "
                  "JSON/Markdown. Optional OpenAI-compatible endpoint (default "
                  "Ollama) suggests formula tweaks."),
    on_list_tools=list_tools_handler,
    on_call_tool=call_tool_handler,
)


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream,
                         server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())