"""Sensor platform to display the best 7-Eleven fuel prices."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import aiohttp
import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components.sensor import (
    PLATFORM_SCHEMA,
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_ATTRIBUTION,
    ATTR_LATITUDE,
    ATTR_LONGITUDE,
    EntityCategory,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import PlatformNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)

_LOGGER = logging.getLogger(__name__)

DOMAIN = "project_zero_three"
BASE_URL = "https://projectzerothree.info"
API_PATH = "/api.php"
API_QUERY = "format=json"
API_URL = f"{BASE_URL}{API_PATH}?{API_QUERY}"
ATTRIBUTION = "Data provided by Project Zero Three"

DEFAULT_UPDATE_FREQUENCY = 5

CONF_UPDATE_FREQUENCY = "update_frequency"
CONF_FUEL_TYPES = "fuel_types"
CONF_REGIONS = "regions"

CONF_ALLOWED_FUEL_TYPES = [
    "E10",
    "U91",
    "U95",
    "U98",
    "Diesel",
    "LPG",
]

CONF_ALLOWED_REGIONS = [
    "All",
    "VIC",
    "NSW",
    "QLD",
    "WA",
    "ACT",
    "All-2",
    "VIC-2",
    "NSW-2",
    "QLD-2",
    "WA-2",
    "ACT-2",
    "All-3",
    "VIC-3",
    "NSW-3",
    "QLD-3",
    "WA-3",
    "ACT-3",
]

FUEL_TYPE_MAP = {fuel.lower(): fuel for fuel in CONF_ALLOWED_FUEL_TYPES}
REGION_MAP = {region.lower(): region for region in CONF_ALLOWED_REGIONS}

DEVICE_INFO = DeviceInfo(
    identifiers={(DOMAIN, "project_zero_three_service")},
    name="7-Eleven Fuel Prices",
    manufacturer="Project Zero Three",
    model="7-Eleven Fuel Lock Monitor",
    entry_type=DeviceEntryType.SERVICE,
    configuration_url=BASE_URL,
)


def _validate_case_insensitive(allowed_map: dict[str, str], label: str):
    """Return a validator that matches strings case-insensitively and returns canonical casing."""

    def validator(value: Any) -> str:
        if not isinstance(value, str):
            raise vol.Invalid(
                f"Expected string for {label}, got {type(value).__name__}"
            )
        canonical = allowed_map.get(value.lower())
        if canonical is None:
            raise vol.Invalid(
                f"Invalid {label} '{value}'. Must be one of {list(allowed_map.values())}"
            )
        return canonical

    return validator


PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {
        vol.Optional(
            CONF_UPDATE_FREQUENCY, default=DEFAULT_UPDATE_FREQUENCY
        ): cv.positive_int,
        vol.Optional(CONF_FUEL_TYPES, default=CONF_ALLOWED_FUEL_TYPES): vol.All(
            cv.ensure_list,
            [_validate_case_insensitive(FUEL_TYPE_MAP, CONF_FUEL_TYPES)],
        ),
        vol.Optional(CONF_REGIONS, default=CONF_ALLOWED_REGIONS): vol.All(
            cv.ensure_list,
            [_validate_case_insensitive(REGION_MAP, CONF_REGIONS)],
        ),
    }
)


def _create_coordinator(
    hass: HomeAssistant, update_frequency: int
) -> DataUpdateCoordinator[dict[str, Any]]:
    """Create the DataUpdateCoordinator for Project Zero Three."""
    session = async_get_clientsession(hass)

    async def async_update_data() -> dict[str, Any]:
        """Fetch latest fuel price payload from Project Zero Three."""
        try:
            async with asyncio.timeout(15):
                response = await session.get(
                    API_URL,
                    headers={
                        "User-Agent": (
                            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/131.0.0.0 Safari/537.36"
                        ),
                        "Accept": "application/json, text/plain, */*",
                        "Accept-Language": "en-AU,en;q=0.9",
                    },
                )
                response.raise_for_status()
                raw_text = await response.text(encoding="utf-8-sig")
                return json.loads(raw_text)
        except (aiohttp.ClientError, TimeoutError, json.JSONDecodeError) as err:
            raise UpdateFailed(
                f"Failed to fetch Project Zero Three price data: {err}"
            ) from err

    return DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=DOMAIN,
        update_method=async_update_data,
        update_interval=timedelta(minutes=update_frequency),
    )


def _build_entities(
    coordinator: DataUpdateCoordinator[dict[str, Any]],
    fuel_types: list[str],
    regions: list[str],
) -> list[SensorEntity]:
    """Build price sensors and the last-updated diagnostic sensor."""
    entities: list[SensorEntity] = [LastUpdatedSensor(coordinator)]

    regions_list = (coordinator.data or {}).get("regions", [])
    for region_data in regions_list:
        region = region_data.get("region")
        if region not in regions:
            continue

        available_fuels = {
            price["type"] for price in region_data.get("prices", []) if "type" in price
        }
        for fuel_type in fuel_types:
            if fuel_type in available_fuels:
                entities.append(StationPriceSensor(coordinator, fuel_type, region))

    return entities


async def async_setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    async_add_entities: AddEntitiesCallback,
    discovery_info: DiscoveryInfoType | None = None,
) -> None:
    """Set up the 7-Eleven Fuel Station sensor platform via YAML."""
    coordinator = _create_coordinator(hass, config[CONF_UPDATE_FREQUENCY])
    await coordinator.async_refresh()

    if not coordinator.last_update_success:
        raise PlatformNotReady from coordinator.last_exception

    entities = _build_entities(
        coordinator,
        config[CONF_FUEL_TYPES],
        config[CONF_REGIONS],
    )
    async_add_entities(entities)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the 7-Eleven Fuel Station sensor platform from a UI config entry."""
    options = {**entry.data, **entry.options}
    coordinator = entry.runtime_data

    entities = _build_entities(
        coordinator,
        options.get(CONF_FUEL_TYPES, CONF_ALLOWED_FUEL_TYPES),
        options.get(CONF_REGIONS, CONF_ALLOWED_REGIONS),
    )
    async_add_entities(entities)


class LastUpdatedSensor(
    CoordinatorEntity[DataUpdateCoordinator[dict[str, Any]]], SensorEntity
):
    """Diagnostic sensor reporting when Project Zero Three last updated its prices."""

    _attr_attribution = ATTRIBUTION
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_device_info = DEVICE_INFO
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_name = "Last Updated"
    _attr_unique_id = "project_zero_three_last_updated"
    _attr_icon = "mdi:clock-check-outline"

    @property
    def native_value(self) -> datetime | None:
        """Convert the root Unix timestamp into a timezone-aware UTC datetime."""
        updated_ts = (self.coordinator.data or {}).get("updated")
        if updated_ts is None:
            return None
        return datetime.fromtimestamp(int(updated_ts), tz=timezone.utc)


class StationPriceSensor(
    CoordinatorEntity[DataUpdateCoordinator[dict[str, Any]]], SensorEntity
):
    """Sensor that reports the best 7-Eleven fuel price for a station."""

    _attr_attribution = ATTRIBUTION
    _attr_device_info = DEVICE_INFO
    _attr_native_unit_of_measurement = "¢/L"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:gas-station"

    def __init__(
        self,
        coordinator: DataUpdateCoordinator[dict[str, Any]],
        fuel_type: str,
        region: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._fuel_type = fuel_type
        self._region = region
        self._attr_unique_id = (
            f"project_zero_three_{fuel_type}"
            if region == "All"
            else f"project_zero_three_{fuel_type}_{region}"
        )

    def _get_price_data(self) -> dict[str, Any] | None:
        """Return the matching price dictionary for this sensor's fuel type and region."""
        regions_list = (self.coordinator.data or {}).get("regions", [])
        region_data = next(
            (r for r in regions_list if r.get("region") == self._region),
            None,
        )
        if not region_data:
            return None
        return next(
            (
                price
                for price in region_data.get("prices", [])
                if price.get("type") == self._fuel_type
            ),
            None,
        )

    @property
    def name(self) -> str:
        """Return the name of the sensor."""
        data = self._get_price_data()
        if not data or not self.registry_entry:
            return self._attr_unique_id
        return f"{data['type']} @ {data['suburb']} {data['postcode']} ({data['state']})"

    @property
    def native_value(self) -> float | None:
        """Return the fuel price."""
        data = self._get_price_data()
        return data.get("price") if data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the state attributes of the sensor."""
        data = self._get_price_data()
        if not data:
            return {}
        return {
            ATTR_LATITUDE: data.get("lat"),
            ATTR_LONGITUDE: data.get("lng"),
            "station_name": data.get("name"),
            "suburb": data.get("suburb"),
            "state": data.get("state"),
            "postcode": data.get("postcode"),
        }
