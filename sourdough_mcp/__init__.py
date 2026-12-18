"""Sourdough Starter MCP Server.

Local-first stdio MCP server for bakers to track starter feed ratios,
fermentation temps, and bake outcomes across experiments.

Store feeds, formulas, and crumb notes as local files; compute hydration
adjustments and schedule forecasts; export JSON/Markdown.

Optional configurable OpenAI-compatible endpoint (default Ollama) suggests
formula tweaks. No keys required.
"""

from . import feeds, formulas, crumb_notes, scheduling, server

__all__ = ["feeds", "formulas", "crumb_notes", "scheduling", "server"]