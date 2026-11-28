"""Config flow for Project Zero Three Fuel Prices."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .sensor import (
    CONF_ALLOWED_FUEL_TYPES,
    CONF_ALLOWED_REGIONS,
    CONF_FUEL_TYPES,
    CONF_REGIONS,
    CONF_UPDATE_FREQUENCY,
    DEFAULT_UPDATE_FREQUENCY,
    DOMAIN,
)


def _build_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Build the UI form schema with multi-select dropdowns."""
    return vol.Schema(
        {
            vol.Required(
                CONF_REGIONS,
                default=defaults.get(CONF_REGIONS, ["VIC"]),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=CONF_ALLOWED_REGIONS,
                    multiple=True,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_FUEL_TYPES,
                default=defaults.get(CONF_FUEL_TYPES, CONF_ALLOWED_FUEL_TYPES),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=CONF_ALLOWED_FUEL_TYPES,
                    multiple=True,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_UPDATE_FREQUENCY,
                default=defaults.get(CONF_UPDATE_FREQUENCY, DEFAULT_UPDATE_FREQUENCY),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=1,
                    max=1440,
                    step=1,
                    unit_of_measurement="minutes",
                    mode=NumberSelectorMode.BOX,
                )
            ),
        }
    )


class ProjectZeroThreeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Project Zero Three Fuel Prices."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        if user_input is not None:
            return self.async_create_entry(
                title="7-Eleven Fuel Prices",
                data=user_input,
            )

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema({}),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return ProjectZeroThreeOptionsFlow(config_entry)


class ProjectZeroThreeOptionsFlow(OptionsFlow):
    """Handle options flow for updating regions, fuel types, or interval."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self._config_entry.data, **self._config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(current),
        )
