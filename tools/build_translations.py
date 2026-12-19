"""Write strings.json and the translations from the texts in ``texts.py``.

Every text is written once, in English and Spanish, next to its key. Run
``python -m tools.build_translations`` after changing ``tools/texts.py``; a
test checks that the three files are up to date.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from custom_components.poolwise.config_flow import (
    OPTIONS_STEPS,
    STEP_BOTTLES_INITIAL,
    STEP_CONTROLLER,
    STEP_ENVIRONMENT,
    STEP_POOL,
    STEP_PUMP,
)

from . import texts

FOLDER = Path(__file__).parents[1] / "custom_components" / "poolwise"
LANGUAGES = {"en": 0, "es": 1}

CONFIG_STEPS: dict[str, tuple[str, ...]] = {
    "user": ("name", *STEP_PUMP),
    "controller": STEP_CONTROLLER,
    "pool": STEP_POOL,
    "environment": STEP_ENVIRONMENT,
    "bottles": STEP_BOTTLES_INITIAL,
}


def _step(step_id: str, keys: tuple[str, ...], index: int) -> dict[str, Any]:
    title, description = texts.STEPS[step_id]
    step: dict[str, Any] = {"title": title[index]}
    if description is not None:
        step["description"] = description[index]
    if keys:
        step["data"] = {key: texts.FIELDS[key][0][index] for key in keys}
        step["data_description"] = {key: texts.FIELDS[key][1][index] for key in keys}
    return step


def _entity(spec: dict[str, Any], index: int) -> dict[str, Any]:
    entity: dict[str, Any] = {"name": spec["name"][index]}
    if "state" in spec:
        entity["state"] = {key: value[index] for key, value in spec["state"].items()}
    if "attributes" in spec:
        entity["state_attributes"] = {
            key: _attribute(value, index) for key, value in spec["attributes"].items()
        }
    return entity


def _attribute(spec: Any, index: int) -> dict[str, Any]:
    if isinstance(spec, dict):
        attribute: dict[str, Any] = {"name": spec["name"][index]}
        attribute["state"] = {k: v[index] for k, v in spec["state"].items()}
        return attribute
    return {"name": spec[index]}


def _service(spec: dict[str, Any], index: int) -> dict[str, Any]:
    return {
        "name": spec["name"][index],
        "description": spec["description"][index],
        "fields": {
            key: {"name": field[0][index], "description": field[1][index]}
            for key, field in spec.get("fields", {}).items()
        },
    }


def build(language: str) -> dict[str, Any]:
    """Return the translation file of a language."""
    index = LANGUAGES[language]
    options_steps = {
        "init": {
            "title": texts.STEPS["init"][0][index],
            "menu_options": {
                step: texts.STEPS[step][0][index] for step in texts.MENU_STEPS
            },
        },
        **{step: _step(step, keys, index) for step, keys in OPTIONS_STEPS.items()},
        **{
            step: _extra_step(spec, index)
            for step, spec in texts.EXTRA_OPTIONS_STEPS.items()
        },
    }
    result: dict[str, Any] = {
        "config": {
            "step": {
                step: _step(step, keys, index) for step, keys in CONFIG_STEPS.items()
            },
            "error": {key: value[index] for key, value in texts.ERRORS.items()},
        },
        "options": {
            "step": options_steps,
            "error": {key: value[index] for key, value in texts.ERRORS.items()},
        },
        "device": {key: {"name": value[index]} for key, value in texts.DEVICES.items()},
        "entity": {
            platform: {key: _entity(spec, index) for key, spec in entities.items()}
            for platform, entities in texts.ENTITIES.items()
        },
        "selector": {
            key: {"options": {o: v[index] for o, v in options.items()}}
            for key, options in texts.SELECTORS.items()
        },
        "services": {
            key: _service(spec, index) for key, spec in texts.SERVICES.items()
        },
        "exceptions": {
            key: {"message": value[index]} for key, value in texts.EXCEPTIONS.items()
        },
    }
    result["issues"] = {key: _issue(spec, index) for key, spec in texts.ISSUES.items()}
    if texts.OPTIONS_ABORT:
        result["options"]["abort"] = {
            key: value[index] for key, value in texts.OPTIONS_ABORT.items()
        }
    if texts.OPTIONS_PROGRESS:
        result["options"]["progress"] = {
            key: value[index] for key, value in texts.OPTIONS_PROGRESS.items()
        }
    return result


def _issue(spec: dict[str, Any], index: int) -> dict[str, Any]:
    """A repair issue with its fix flow, or one that only tells."""
    if "steps" not in spec:
        return {
            "title": spec["title"][index],
            "description": spec["description"][index],
        }
    steps: dict[str, Any] = {}
    for step_id, step in spec["steps"].items():
        if "fields" in step:
            keys = OPTIONS_STEPS[step["fields"]]
            built = _step(step["fields"], keys, index)
            built["title"] = step["title"][index]
            built["description"] = step["description"][index]
        else:
            built = _extra_step(step, index)
        steps[step_id] = built
    return {
        "title": spec["title"][index],
        "fix_flow": {
            "step": steps,
            "error": {key: value[index] for key, value in texts.ERRORS.items()},
            "abort": {key: value[index] for key, value in spec["abort"].items()},
        },
    }


def _extra_step(spec: dict[str, Any], index: int) -> dict[str, Any]:
    step: dict[str, Any] = {"title": spec["title"][index]}
    if "description" in spec:
        step["description"] = spec["description"][index]
    if "data" in spec:
        step["data"] = {k: v[0][index] for k, v in spec["data"].items()}
        step["data_description"] = {k: v[1][index] for k, v in spec["data"].items()}
    return step


def render(language: str) -> str:
    """Return the JSON text of a language."""
    return json.dumps(build(language), ensure_ascii=False, indent=2) + "\n"


FILES = {
    FOLDER / "strings.json": "en",
    FOLDER / "translations" / "en.json": "en",
    FOLDER / "translations" / "es.json": "es",
}


def main() -> None:
    """Write the three files."""
    for path, language in FILES.items():
        path.write_text(render(language), encoding="utf-8")


if __name__ == "__main__":
    main()
