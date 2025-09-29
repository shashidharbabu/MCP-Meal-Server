from __future__ import annotations

import logging
import sys
from typing import Any, Dict, List, Optional

import httpx
from mcp.server.fastmcp import FastMCP

logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("meals-server")

app = FastMCP("meals")


BASE_URL = "https://www.themealdb.com/api/json/v1/1"


def _get(path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    url = f"{BASE_URL}{path}"
    log.debug("HTTP GET %s params=%s", url, params)
    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        r = client.get(url, params=params)
        r.raise_for_status()
        return r.json()


def _clamp_limit(value: Optional[int], default: int, min_v: int, max_v: int) -> int:
    try:
        if value is None:
            return default
        i = int(value)
    except Exception:
        return default
    return max(min_v, min(i, max_v))


def _map_brief(meal: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": meal.get("idMeal"),
        "name": meal.get("strMeal"),
        "area": meal.get("strArea"),
        "category": meal.get("strCategory"),
        "thumb": meal.get("strMealThumb"),
    }


def _map_card(meal: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": meal.get("idMeal"),
        "name": meal.get("strMeal"),
        "thumb": meal.get("strMealThumb"),
    }


def _map_full(meal: Dict[str, Any]) -> Dict[str, Any]:
    ingredients: List[Dict[str, str]] = []
    for i in range(1, 21):  # TheMealDB exposes up to 20 pairs
        name = (meal.get(f"strIngredient{i}") or "").strip()
        measure = (meal.get(f"strMeasure{i}") or "").strip()
        if name:
            ingredients.append({"name": name, "measure": measure})
    return {
        "id": meal.get("idMeal"),
        "name": meal.get("strMeal"),
        "category": meal.get("strCategory"),
        "area": meal.get("strArea"),
        "instructions": meal.get("strInstructions"),
        "image": meal.get("strMealThumb"),
        "source": meal.get("strSource"),
        "youtube": meal.get("strYoutube"),
        "ingredients": ingredients,
    }


@app.tool()
def search_meals_by_name(query: str, limit: int = 5) -> Dict[str, Any]:
    
    lim = _clamp_limit(limit, default=5, min_v=1, max_v=25)
    if not query or not query.strip():
        return {"results": [], "message": "query is empty"}

    try:
        data = _get("/search.php", {"s": query.strip()})
        meals = data.get("meals")
        if not meals:
            return {"results": [], "message": "no matches"}
        results = [_map_brief(m) for m in meals[:lim]]
        return {"results": results, "message": ""}
    except Exception as e:
        log.exception("search_meals_by_name failed")
        raise RuntimeError(f"search_meals_by_name error: {e}")


@app.tool()
def meals_by_ingredient(ingredient: str, limit: int = 12) -> Dict[str, Any]:
    
    lim = _clamp_limit(limit, default=12, min_v=1, max_v=50)
    if not ingredient or not ingredient.strip():
        return {"results": [], "message": "ingredient is empty"}

    try:
        data = _get("/filter.php", {"i": ingredient.strip()})
        meals = data.get("meals")
        if not meals:
            return {"results": [], "message": "no matches"}
        results = [_map_card(m) for m in meals[:lim]]
        return {"results": results, "message": ""}
    except Exception as e:
        log.exception("meals_by_ingredient failed")
        raise RuntimeError(f"meals_by_ingredient error: {e}")


@app.tool()
def meal_details(id: str | int) -> Dict[str, Any]:
    
    sid = str(id).strip()
    if not sid:
        return {"message": "id is empty"}

    try:
        data = _get("/lookup.php", {"i": sid})
        meals = data.get("meals")
        if not meals:
            return {"message": "no matches"}
        meal = meals[0]
        return _map_full(meal)
    except Exception as e:
        log.exception("meal_details failed")
        raise RuntimeError(f"meal_details error: {e}")


@app.tool()
def random_meal() -> Dict[str, Any]:
    
    try:
        data = _get("/random.php")
        meals = data.get("meals")
        if not meals:
            return {"message": "no matches"}
        return _map_full(meals[0])
    except Exception as e:
        log.exception("random_meal failed")
        raise RuntimeError(f"random_meal error: {e}")


if __name__ == "__main__":
    app.run()
