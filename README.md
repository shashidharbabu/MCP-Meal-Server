# MCP Meal Server

Lightweight MCP server exposing TheMealDB tools for search and retrieval.

## Tools
- search_meals_by_name(query, limit=5)
- meals_by_ingredient(ingredient, limit=12)
- meal_details(id)
- random_meal()

## Run locally
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && python meals_server.py

## Requirements
- Python 3.10+
- Internet access (TheMealDB)
