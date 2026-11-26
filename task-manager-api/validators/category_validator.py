import re

from config.constants import COLOR_PATTERN, DEFAULT_COLOR
from middlewares.error_handler import ValidationError
from validators.common import require_json_object


def validate_category_create(data):
    require_json_object(data)
    return {
        "name": _validate_name(data.get("name")),
        "description": _validate_description(data.get("description", "")),
        "color": _validate_color(data.get("color", DEFAULT_COLOR)),
    }


def validate_category_update(data):
    require_json_object(data, allow_empty=True)
    cleaned = {}
    if "name" in data:
        cleaned["name"] = _validate_name(data["name"])
    if "description" in data:
        cleaned["description"] = _validate_description(data["description"])
    if "color" in data:
        cleaned["color"] = _validate_color(data["color"])
    return cleaned


def _validate_name(name):
    if not name:
        raise ValidationError("Nome é obrigatório")
    if not isinstance(name, str):
        raise ValidationError("Nome deve ser texto")
    return name


def _validate_description(description):
    if description is not None and not isinstance(description, str):
        raise ValidationError("Descrição deve ser texto")
    return description


def _validate_color(color):
    if not isinstance(color, str) or not re.match(COLOR_PATTERN, color):
        raise ValidationError("Cor inválida. Use o formato #RRGGBB")
    return color
