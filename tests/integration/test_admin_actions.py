"""The two actions that save into the options of the entry are for
administrators only; an automation, which carries no user, still calls them."""

from __future__ import annotations

from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import Unauthorized
import pytest
from pytest_homeassistant.common import MockConfigEntry, MockUser

from custom_components.poolwise.const import (
    CONF_PH_FLOW_OFFSET_MANUAL,
    CONF_PH_FLOW_OFFSET_MODE,
    DOMAIN,
)

from .conftest import set_sources, setup_entry

PROBE_TYPE = "ph_probe_type"
FLOW_OFFSET = {"probe": "ph", "mode": "manual", "value": 0.5}
NEW_PROBE = {"probe": "ph", "probe_type": "atlas_lab"}


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    set_sources(hass)
    await setup_entry(hass, entry)
    return dict(entry.options)


def _context(user: User | None) -> Context:
    return Context(user_id=user.id if user else None)


async def _plain_user(hass: HomeAssistant) -> User:
    """A user of the house who is not an administrator."""
    user = MockUser(name="Plain user").add_to_hass(hass)
    assert not user.is_admin
    return user


@pytest.mark.parametrize(
    ("action", "data"),
    [("set_flow_offset", FLOW_OFFSET), ("new_probe", NEW_PROBE)],
)
async def test_a_user_who_is_not_an_administrator_is_refused(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    action: str,
    data: dict[str, Any],
) -> None:
    before = await _setup(hass, mock_entry)
    user = await _plain_user(hass)

    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN, action, data, blocking=True, context=_context(user)
        )
    await hass.async_block_till_done()
    assert dict(mock_entry.options) == before


@pytest.mark.parametrize("who", ["admin", "automation"])
async def test_set_flow_offset_for_an_administrator_and_an_automation(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    hass_admin_user: MockUser,
    who: str,
) -> None:
    await _setup(hass, mock_entry)
    user = hass_admin_user if who == "admin" else None

    response = await hass.services.async_call(
        DOMAIN,
        "set_flow_offset",
        FLOW_OFFSET,
        blocking=True,
        return_response=True,
        context=_context(user),
    )
    await hass.async_block_till_done()
    # It still answers with the model of the offset.
    assert (response["mode"], response["offset"]) == ("manual", 0.5)
    assert mock_entry.options[CONF_PH_FLOW_OFFSET_MODE] == "manual"
    assert mock_entry.options[CONF_PH_FLOW_OFFSET_MANUAL] == 0.5


@pytest.mark.parametrize("who", ["admin", "automation"])
async def test_new_probe_for_an_administrator_and_an_automation(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    hass_admin_user: MockUser,
    who: str,
) -> None:
    before = await _setup(hass, mock_entry)
    assert before.get(PROBE_TYPE) != "atlas_lab"
    user = hass_admin_user if who == "admin" else None

    await hass.services.async_call(
        DOMAIN, "new_probe", NEW_PROBE, blocking=True, context=_context(user)
    )
    await hass.async_block_till_done()
    assert mock_entry.options[PROBE_TYPE] == "atlas_lab"
