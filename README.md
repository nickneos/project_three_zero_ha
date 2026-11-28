# Project Zero Three (Cheapest 7-11 Fuel Prices) for Home Assistant

A custom Home Assistant integration that tracks the cheapest 7-Eleven fuel prices across Australia using [Project Zero Three](https://projectzerothree.info) data.

<p align="center">
  <img src="./img/1.png" alt="7-Eleven Fuel Prices">
</p>

## Features

- **UI Configuration & Options Flow:** Set up and customize regions, fuel types, and update intervals directly from **Settings → Devices & Services** (no YAML required).
- **Multi-Region Support:** Track national best prices (`All`, `All-2`, `All-3`) or state-specific rankings (`VIC`, `NSW`, `QLD`, `WA`, `ACT`, plus `-2` and `-3` runner-up rankings).
- **All 7-Eleven Fuel Types:** Supports `E10`, `U91`, `U95`, `U98`, `Diesel`, and `LPG`.
- **Rich Station Attributes:** Each sensor includes the cheapest station's name, suburb, state, postcode, latitude, and longitude—ready for Home Assistant Map cards and automations.
- **Diagnostic Timestamp Sensor:** Includes a `Last Updated` diagnostic sensor showing when Project Zero Three last refreshed its prices.
- **YAML Backwards-Compatible:** Still supports legacy `configuration.yaml` setup with case-insensitive `regions` and `fuel_types` matching.

---

## Installation

### Option 1: HACS (Recommended)

1. Ensure [HACS](https://hacs.xyz) is installed in your Home Assistant instance.
2. Open **HACS → Integrations**, click the three-dot menu in the top right, and select **Custom repositories**.
3. Paste `https://github.com/nickneos/project_three_zero_ha`, select **Integration** as the category, and click **Add**.
4. Search for **Project Zero Three (Cheapest 7-11 Fuel Prices)** in HACS and click **Download**.
5. **Restart Home Assistant**.

### Option 2: Manual Installation

1. Copy the `custom_components/project_zero_three` folder into your Home Assistant `config/custom_components/` directory.
2. **Restart Home Assistant**.

---

## Configuration

### UI Setup (Recommended)

1. Go to **Settings → Devices & Services**.
2. Click **+ Add Integration** and search for **Project Zero Three (Cheapest 7-11 Fuel Prices)**.
3. Select your desired **Regions**, **Fuel types**, and **Update frequency** (in minutes).
4. To change your selections later, click **Configure** on the **7-Eleven Fuel Prices** integration card.

### YAML Setup (Optional)

If you prefer configuring via `configuration.yaml`, add the following under `sensor:`:

```yaml
sensor:
  - platform: project_zero_three
    update_frequency: 5 # Optional, in minutes (default: 5)
    regions: # Optional (default: all regions)
      - VIC
      - VIC-2
      - All
    fuel_types: # Optional (default: all fuel types)
      - U91
      - U98
      - Diesel
```

---

## Entities & Attributes

All entities are grouped under a single **7-Eleven Fuel Prices** service device.

| Entity | Description | Unit |
| :--- | :--- | :--- |
| `sensor.project_zero_three_<fuel>` | Cheapest national price (`All` region) for the given fuel type | `¢/L` |
| `sensor.project_zero_three_<fuel>_<region>` | Cheapest price for the specified region (e.g., `VIC`, `NSW-2`, `ACT`) | `¢/L` |
| `sensor.last_updated` | Diagnostic timestamp indicating when Project Zero Three last updated its data | Timestamp |

### Sensor State Attributes

Each fuel price sensor exposes the following attributes:

- `station_name`: Name of the 7-Eleven store (e.g., `11-Seven Melton`)
- `suburb`: Suburb of the store
- `state`: State or territory (`VIC`, `NSW`, `QLD`, `WA`, `ACT`)
- `postcode`: Store postcode
- `latitude` / `longitude`: GPS coordinates of the store

---

## Dashboard Card Examples

### Entities Card

```yaml
type: entities
title: Best 7-Eleven Fuel Prices (VIC)
entities:
  - entity: sensor.project_zero_three_e10_vic
  - entity: sensor.project_zero_three_u91_vic
  - entity: sensor.project_zero_three_u95_vic
  - entity: sensor.project_zero_three_u98_vic
  - entity: sensor.project_zero_three_diesel_vic
  - entity: sensor.project_zero_three_lpg_vic
  - entity: sensor.last_updated
```

### Map Card

Because each sensor includes `latitude` and `longitude` attributes, you can plot the cheapest stations directly on a Home Assistant Map card:

```yaml
type: map
title: Cheapest 7-Eleven Stations
entities:
  - entity: sensor.project_zero_three_u91_vic
  - entity: sensor.project_zero_three_u98_vic
  - entity: sensor.project_zero_three_diesel_vic
```

---

## Credits

- Fuel price data provided by [Project Zero Three](https://projectzerothree.info).
- Originally forked from [`atymic/project_three_zero_ha`](https://github.com).
