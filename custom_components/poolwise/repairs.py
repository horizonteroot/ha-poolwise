"""Repairs of PoolWise: things only the user can settle."""

from __future__ import annotations

from typing import Any

from homeassistant import data_entry_flow
from homeassistant.components.repairs import RepairsFlow
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
import voluptuous as vol

from .config_flow import STEP_POOL, build_schema, step_values, validate
from .const import DEFAULT_PARAMETERS, ISSUE_GEOMETRY, ISSUE_LEARNED_VOLUME

CONF_ACTION = "action"
ACTION_ACCEPT = "accept"
ACTION_IGNORE = "ignore"


def _entry(hass: HomeAssistant, data: dict[str, Any] | None) -> ConfigEntry | None:
    entry_id = (data or {}).get("entry_id")
    return hass.config_entries.async_get_entry(entry_id) if entry_id else None


class PoolGeometryRepairFlow(RepairsFlow):
    """Ask for the measures of the pool."""

    def __init__(self, entry: ConfigEntry | None) -> None:
        """Initialise."""
        self._entry = entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """Go to the form."""
        return await self.async_step_pool()

    async def async_step_pool(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """The same form as the Pool section of the options."""
        entry = self._entry
        if entry is None:
            return self.async_abort(reason="entry_missing")
        current = {**DEFAULT_PARAMETERS, **entry.options}
        errors: dict[str, str] = {}
        if user_input is not None:
            values = step_values(STEP_POOL, user_input)
            errors = validate(STEP_POOL, values)
            if not errors:
                self.hass.config_entries.async_update_entry(
                    entry, options={**entry.options, **values}
                )
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
                return self.async_create_entry(data={})
            current = {**current, **user_input}
        return self.async_show_form(
            step_id="pool", data_schema=build_schema(STEP_POOL, current), errors=errors
        )


class LearnedVolumeRepairFlow(RepairsFlow):
    """Choose between the configured volume and the learned one."""

    def __init__(self, entry: ConfigEntry | None) -> None:
        """Initialise."""
        self._entry = entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """Go to the choice."""
        return await self.async_step_choose()

    async def async_step_choose(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """Accept the learned volume or ignore it."""
        entry = self._entry
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="entry_missing")
        coordinator = entry.runtime_data
        if user_input is not None:
            await coordinator.async_accept_learned_volume(
                user_input[CONF_ACTION] == ACTION_ACCEPT
            )
            return self.async_create_entry(data={})
        configured, _ = coordinator.geometry.volume()
        learned = coordinator.learned_volume.value
        schema = vol.Schema(
            {
                vol.Required(CONF_ACTION, default=ACTION_IGNORE): SelectSelector(
                    SelectSelectorConfig(
                        options=[ACTION_ACCEPT, ACTION_IGNORE],
                        translation_key="learned_volume_action",
                        mode=SelectSelectorMode.LIST,
                    )
                )
            }
        )
        return self.async_show_form(
            step_id="choose",
            data_schema=schema,
            description_placeholders={
                "configured": f"{configured or 0:.1f}",
                "learned": f"{learned or 0:.1f}",
            },
        )


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None
) -> RepairsFlow:
    """Return the flow that fixes an issue."""
    entry = _entry(hass, data)
    if issue_id.startswith(ISSUE_LEARNED_VOLUME):
        return LearnedVolumeRepairFlow(entry)
    assert issue_id.startswith(ISSUE_GEOMETRY)
    return PoolGeometryRepairFlow(entry)
