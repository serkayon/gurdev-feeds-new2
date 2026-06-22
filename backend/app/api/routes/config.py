# Configuration routes for product/recipe setup.

from datetime import datetime

from sqlalchemy import select

from ..common import db_session, dt, error, json_body
from ..blueprint_compat import Blueprint, jsonify, request
from app.models.config import Recipe
from ...services.material_row_helpers import recipe_material_payload, set_batch_material_rows
from ...utils.timezone import utc_now

config_bp = Blueprint("config", __name__, url_prefix="/api/config")


def _parse_recipe_materials(materials: object) -> list[dict]:
    """Parse recipe materials."""
    if not isinstance(materials, list) or len(materials) == 0:
        raise ValueError("materials is required and must be a non-empty list")

    parsed: list[dict] = []
    seen_rm_names: set[str] = set()
    for index, item in enumerate(materials, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"materials[{index}] must be an object")

        rm_name = str(item.get("rm_name") or "").strip()
        if not rm_name:
            raise ValueError(f"materials[{index}].rm_name is required")
        rm_key = rm_name.lower()
        if rm_key in seen_rm_names:
            raise ValueError(f"materials[{index}].rm_name is duplicated")
        seen_rm_names.add(rm_key)

        try:
            quantity = float(
                item.get("quantity")
                if item.get("quantity") not in (None, "")
                else item.get("percentage")
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"materials[{index}].quantity must be a number") from exc
        if quantity <= 0:
            raise ValueError(f"materials[{index}].quantity must be greater than 0")

        parsed.append({"rm_name": rm_name, "quantity": quantity})

    if len(parsed) > 30:
        raise ValueError("A recipe can contain at most 30 raw materials")
    return parsed


def _set_recipe_materials(recipe: Recipe, materials: list[dict]) -> None:
    """Set recipe materials."""
    for index in range(1, 31):
        setattr(recipe, f"rm{index}_name", None)
        setattr(recipe, f"rm{index}_weight", None)
    for index, material in enumerate(materials, start=1):
        setattr(recipe, f"rm{index}_name", material["rm_name"])
        setattr(recipe, f"rm{index}_weight", material["quantity"])


def _serialize_recipe(recipe: Recipe) -> dict:
    """Serialize recipe."""
    return {
        "id": recipe.id,
        "recipe_id": recipe.recipe_id,
        "name": recipe.name,
        "created_at": dt(recipe.created_at),
        "last_modified_at": dt(recipe.last_modified_at),
        "materials": [
            {
                "id": index,
                "recipe_id": recipe.id,
                "rm_name": item["rm_name"],
                "quantity": item["quantity"],
                "created_at": dt(recipe.created_at),
                "last_modified_at": dt(recipe.last_modified_at),
            }
            for index, item in enumerate(recipe_material_payload(recipe), start=1)
        ],
    }


def _parse_recipe_id(raw_value: object) -> str:
    """Parse recipe id."""
    value = str(raw_value or "").strip()
    if not value:
        raise ValueError("recipe_id is required")
    if len(value) > 50:
        raise ValueError("recipe_id must be 50 characters or fewer")
    return value


def _next_recipe_id(db) -> str:
    """Next recipe id."""
    existing = {
        str(value or "").strip()
        for value in db.execute(select(Recipe.recipe_id)).scalars().all()
    }
    for index in range(1, 1000):
        candidate = f"R{index:03d}"
        if candidate not in existing:
            return candidate
    return f"R{len(existing) + 1:03d}"


@config_bp.get("/product-types")
def list_product_types():
    """List product types."""
    with db_session() as db:
        rows = db.execute(select(Recipe).order_by(Recipe.name.asc())).scalars().all()
    return jsonify([row.name for row in rows])


def _serialize_product_type(recipe: Recipe) -> dict:
    """Serialize product type."""
    return {
        "id": recipe.id,
        "name": recipe.name,
        "created_at": dt(recipe.created_at),
        "last_modified_at": dt(recipe.last_modified_at),
    }


@config_bp.get("/product-types/manage")
def list_product_types_manage():
    """List product types manage."""
    with db_session() as db:
        rows = db.execute(select(Recipe).order_by(Recipe.name.asc())).scalars().all()
    return jsonify([_serialize_product_type(row) for row in rows])


@config_bp.post("/product-types")
def add_product_type():
    """Add product type."""
    name = request.args.get("name", "").strip()
    if not name:
        try:
            payload = json_body()
            name = str(payload.get("name") or "").strip()
        except ValueError:
            name = ""
    if not name:
        return error("Product type name is required")

    with db_session() as db:
        existing = db.execute(select(Recipe).where(Recipe.name == name)).scalars().one_or_none()
        if existing:
            return error("Product type already exists")
        row = Recipe(recipe_id=_next_recipe_id(db), name=name)
        db.add(row)
        db.flush()
        return jsonify(_serialize_product_type(row))


@config_bp.put("/product-types/<int:product_type_id>")
def update_product_type(product_type_id: int):
    """Update product type."""
    name = request.args.get("name", "").strip()
    if not name:
        return error("Product type name is required")

    with db_session() as db:
        row = db.get(Recipe, product_type_id)
        if not row:
            return error("Product type not found", 404)
        existing = (
            db.execute(select(Recipe).where(Recipe.name == name, Recipe.id != product_type_id))
            .scalars()
            .one_or_none()
        )
        if existing:
            return error("Product type already exists")
        row.name = name
        row.last_modified_at = utc_now()
        db.flush()
        return jsonify(_serialize_product_type(row))


@config_bp.delete("/product-types/<int:product_type_id>")
def delete_product_type(product_type_id: int):
    """Delete product type."""
    with db_session() as db:
        row = db.get(Recipe, product_type_id)
        if not row:
            return error("Product type not found", 404)
        db.delete(row)
        db.flush()
        return jsonify({"id": product_type_id, "deleted": True})


@config_bp.get("/recipes")
def list_recipes():
    """List recipes."""
    with db_session() as db:
        rows = db.execute(select(Recipe).order_by(Recipe.name.asc())).scalars().all()
    return jsonify([_serialize_recipe(row) for row in rows])


@config_bp.post("/recipes")
def add_recipe():
    """Add recipe."""
    try:
        payload = json_body()
        recipe_id = _parse_recipe_id(payload.get("recipe_id") or "")
        name = str(payload.get("name") or "").strip()
        if not name:
            raise ValueError("name is required")
        materials = _parse_recipe_materials(payload.get("materials"))
    except ValueError as exc:
        return error(str(exc))

    with db_session() as db:
        if db.execute(select(Recipe).where(Recipe.name == name)).scalars().one_or_none():
            return error("Recipe name already exists")
        if db.execute(select(Recipe).where(Recipe.recipe_id == recipe_id)).scalars().one_or_none():
            return error(f"Recipe ID {recipe_id} already exists")

        recipe = Recipe(recipe_id=recipe_id, name=name)
        _set_recipe_materials(recipe, materials)
        db.add(recipe)
        db.flush()
        return jsonify(_serialize_recipe(recipe))


@config_bp.put("/recipes/<int:recipe_id>")
def update_recipe(recipe_id: int):
    """Update recipe."""
    try:
        payload = json_body()
        new_recipe_code = _parse_recipe_id(payload.get("recipe_id") or "")
        name = str(payload.get("name") or "").strip()
        if not name:
            raise ValueError("name is required")
        materials = _parse_recipe_materials(payload.get("materials"))
    except ValueError as exc:
        return error(str(exc))

    with db_session() as db:
        recipe = db.get(Recipe, recipe_id)
        if not recipe:
            return error("Recipe not found", 404)
        existing_name = (
            db.execute(select(Recipe).where(Recipe.name == name, Recipe.id != recipe_id))
            .scalars()
            .one_or_none()
        )
        if existing_name:
            return error("Recipe name already exists")
        existing_code = (
            db.execute(select(Recipe).where(Recipe.recipe_id == new_recipe_code, Recipe.id != recipe_id))
            .scalars()
            .one_or_none()
        )
        if existing_code:
            return error(f"Recipe ID {new_recipe_code} already exists")

        recipe.recipe_id = new_recipe_code
        recipe.name = name
        _set_recipe_materials(recipe, materials)
        recipe.last_modified_at = utc_now()
        db.flush()
        return jsonify(_serialize_recipe(recipe))


@config_bp.delete("/recipes/<int:recipe_id>")
def delete_recipe(recipe_id: int):
    """Delete recipe."""
    with db_session() as db:
        recipe = db.get(Recipe, recipe_id)
        if not recipe:
            return error("Recipe not found", 404)
        db.delete(recipe)
        db.flush()
        return jsonify({"id": recipe_id, "deleted": True})
