"""The boost blueprint is a valid automation blueprint that calls PoolWise."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.blueprint import Blueprint
from homeassistant.util.yaml import load_yaml_dict

PATH = (
    Path(__file__).parents[1]
    / "blueprints"
    / "automation"
    / "poolwise"
    / "boost_from_button.yaml"
)


def test_boost_blueprint_is_valid() -> None:
    blueprint = Blueprint(
        load_yaml_dict(str(PATH)), expected_domain="automation", schema=lambda x: x
    )
    assert blueprint.name == "PoolWise boost from a push button"
    assert set(blueprint.inputs) == {"button", "action", "boost_active", "duration"}
    text = PATH.read_text()
    assert "action: poolwise.boost" in text
    assert "action: poolwise.cancel_boost" in text
    assert "horizonteroot/ha-poolwise" in blueprint.metadata["source_url"]
