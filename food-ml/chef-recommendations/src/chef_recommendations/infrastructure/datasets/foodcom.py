import ast
import csv
from collections import defaultdict
from pathlib import Path
from typing import Any


def _parse_list(value: str | None) -> list[str]:
    if not value:
        return []
    try:
        parsed = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return []
    return [str(item) for item in parsed] if isinstance(parsed, (list, tuple)) else []


def load_foodcom_recipes(data_dir: Path) -> list[dict[str, Any]]:
    """Read the two canonical RAW CSVs; aggregate interactions without retaining user IDs."""
    recipes_path = data_dir / "RAW_recipes.csv"
    interactions_path = data_dir / "RAW_interactions.csv"
    if not recipes_path.is_file() or not interactions_path.is_file():
        raise FileNotFoundError(
            f"Expected {recipes_path.name} and {interactions_path.name} in {data_dir}"
        )

    rating_sum: dict[int, float] = defaultdict(float)
    rating_count: dict[int, int] = defaultdict(int)
    with interactions_path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            try:
                recipe_id = int(row["recipe_id"])
                rating = float(row["rating"])
            except (KeyError, TypeError, ValueError):
                continue
            if 1 <= rating <= 5:
                rating_sum[recipe_id] += rating
                rating_count[recipe_id] += 1

    recipes = []
    with recipes_path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            try:
                recipe_id = int(row["id"])
            except (KeyError, TypeError, ValueError):
                continue
            ingredients = _parse_list(row.get("ingredients"))
            tags = _parse_list(row.get("tags"))
            count = rating_count[recipe_id]
            recipes.append(
                {
                    "id": recipe_id,
                    "name": row.get("name", ""),
                    "description": row.get("description", ""),
                    "ingredients": " ".join(ingredients),
                    "tags": " ".join(tags),
                    "minutes": _positive_int(row.get("minutes")),
                    "average_rating": round(rating_sum[recipe_id] / count, 3) if count else None,
                    "rating_count": count,
                }
            )
    return recipes


def _positive_int(value: str | None) -> int | None:
    try:
        number = int(value or "")
    except ValueError:
        return None
    return number if 0 < number < 1440 else None
