# Ami Pod for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/johannleroux/ami-pod-ha/actions/workflows/validate.yml/badge.svg)](https://github.com/johannleroux/ami-pod-ha/actions/workflows/validate.yml)

This custom integration brings your **Ami Pod** into Home Assistant. It polls the Ami Pod cloud service and creates a Home Assistant entity for each value your Ami Pod reports, such as water temperature, heater state and pump state. You can then use them on dashboards and in automations.

Each user connects with their own **Ami Pod Key**, which Ami Pod supplies. The integration doesn't include a key. Yours is stored only in your own Home Assistant.

---

## Contents

- [Requirements](#requirements)
- [Get your Ami Pod Key](#get-your-ami-pod-key)
- [Installation](#installation)
  - [Option A: HACS (recommended)](#option-a-hacs-recommended)
  - [Option B: Manual](#option-b-manual)
- [Configuration](#configuration)
- [Options](#options)
- [Entities](#entities)
- [Changing or renewing your Ami Pod Key](#changing-or-renewing-your-ami-pod-key)
- [Example automations](#example-automations)
- [Troubleshooting](#troubleshooting)
- [Privacy and security](#privacy-and-security)
- [Removing the integration](#removing-the-integration)
- [Disclaimer](#disclaimer)

---

## Requirements

- Home Assistant **2025.1** or newer
- An Ami Pod with internet access
- An **Ami Pod Key** from Ami Pod
- Optionally, [HACS](https://hacs.xyz) for easy install and updates

## Get your Ami Pod Key

Your Ami Pod Key is a personal access key issued by **Ami Pod**. If you don't have one, ask Ami Pod for your API key.

Treat the key like a password. Anyone who has it can read your Ami Pod's status. Don't post it in forums, screenshots or GitHub issues.

You can check that the key works before setting up Home Assistant. Run the following from any computer and replace `<YOUR_API_KEY>` with your key:

```bash
curl -s -H "Authorization: Bearer <YOUR_API_KEY>" \
  https://amipodbe.simpleapps.co.za/webhook/amipod/api/v1/status | python3 -m json.tool
```

If the key is valid, you get a block of JSON showing your Ami Pod's current status. Each value in that JSON becomes an entity in Home Assistant.

## Installation

### Option A: HACS (recommended)

1. In Home Assistant, open **HACS**.
2. Open the **⋮** menu in the top-right corner and choose **Custom repositories**.
3. Fill in the dialog:
   - **Repository:** `https://github.com/johannleroux/ami-pod-ha`
   - **Type:** `Integration`
4. Select **Add**, then close the dialog.
5. Search HACS for **Ami Pod**, open it and select **Download**.
6. **Restart Home Assistant** under **Settings → System → Restart**.

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=johannleroux&repository=ami-pod-ha&category=integration)

### Option B: Manual

1. Download this repository as a ZIP from **Code → Download ZIP**, or download the latest release.
2. Copy the `custom_components/ami_pod` folder into the `custom_components` folder of your Home Assistant configuration directory. Create `custom_components` if it doesn't exist yet. The result should look like this:

   ```
   config/
   └── custom_components/
       └── ami_pod/
           ├── __init__.py
           ├── manifest.json
           └── ...
   ```

3. **Restart Home Assistant.**

You can use the File editor, Studio Code Server, Samba or SSH add-ons to copy the files.

## Configuration

Setup happens entirely in the Home Assistant interface. Nothing goes in `configuration.yaml`.

1. Go to **Settings → Devices & services**.
2. Select **+ Add integration** and search for **Ami Pod**.
3. Paste your **Ami Pod Key** and select **Submit**.

[![Open your Home Assistant instance and start setting up Ami Pod.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ami_pod)

Home Assistant checks the key straight away by calling the Ami Pod service:

| Message | Meaning |
|---|---|
| *That Ami Pod Key was not accepted* | The key is wrong or has been revoked. Check it with Ami Pod. |
| *Could not reach the Ami Pod service* | Home Assistant couldn't connect. Check its internet connection, then try again. |
| *This Ami Pod Key is already set up* | That key has already been added. |

Once the key is accepted, an **Ami Pod** device appears with its entities.

## Options

To change how often Home Assistant asks Ami Pod for an update, go to **Settings → Devices & services → Ami Pod → Configure** and set **Update interval (seconds)**.

- Default: **60 seconds**
- Allowed range: **15 to 3600 seconds**

Shorter intervals give fresher values but send more requests to Ami Pod. The integration reloads automatically when you save.

## Entities

The integration reads the Ami Pod **status** reply and creates one entity for each value in it:

| Value in the status reply | Home Assistant entity |
|---|---|
| `true` / `false` | **Binary sensor** (on/off) |
| A number | **Sensor**, with history graphs and long-term statistics |
| Short text, such as a mode or a timestamp | **Sensor** |

Entity names come from the field names. For example, `water.temperature` becomes **Ami Pod Water Temperature** (`sensor.ami_pod_water_temperature`). Values inside lists are numbered from 0, so the first pump's `state` becomes `sensor.ami_pod_pumps_0_state`.

Some field names get extra handling automatically:

- Names containing `temp` show as **temperatures in °C**, or in °F if the name ends in `_f` or `fahrenheit`.
- `ph` shows as **pH**.
- Names containing `humidity` or `battery` show as **percentages**.

You can rename an entity, change its icon or hide it under **Settings → Devices & services → Entities**.

> **New fields:** if Ami Pod adds a new value to its status reply later, reload the integration (**⋮ → Reload**) to create an entity for it.
>
> **Control:** this version only reads the status. It doesn't switch anything on the Ami Pod.

## Changing or renewing your Ami Pod Key

If Ami Pod issues you a new key, or your old key stops working, Home Assistant shows a **Repair / Re-authenticate** notice under **Settings → Devices & services**.

1. Select **Reconfigure** or **Re-authenticate** on the Ami Pod card.
2. Paste your new Ami Pod Key and submit.

Your entities, history and automations stay as they are.

## Example automations

The entity IDs below are examples. Use the ones your Ami Pod actually creates.

**Notify when the hot tub is ready:**

```yaml
automation:
  - alias: "Hot tub is ready"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.ami_pod_water_temperature
        above: 37.5
    actions:
      - action: notify.notify
        data:
          message: "The hot tub is at {{ states('sensor.ami_pod_water_temperature') }} °C. Enjoy!"
```

**Alert if Ami Pod stops reporting:**

```yaml
automation:
  - alias: "Ami Pod offline"
    triggers:
      - trigger: state
        entity_id: sensor.ami_pod_water_temperature
        to: "unavailable"
        for: "00:15:00"
    actions:
      - action: notify.notify
        data:
          message: "Ami Pod has not reported for 15 minutes."
```

## Troubleshooting

**Ami Pod doesn't appear in *Add integration*.**
Make sure the folder is at `config/custom_components/ami_pod` (not nested one level deeper), restart Home Assistant, then refresh your browser.

**All entities show *Unavailable*.**
Home Assistant couldn't get a reply from Ami Pod at the last update. Check the Home Assistant internet connection, then test your key with the `curl` command [above](#get-your-ami-pod-key).

**An entity I expected is missing.**
Only simple values become entities: numbers, true/false and text up to 255 characters. Check the status reply with the `curl` command. If the field was added recently, reload the integration.

**Turn on debug logging.**
Add this to `configuration.yaml` and restart:

```yaml
logger:
  default: warning
  logs:
    custom_components.ami_pod: debug
```

Then look at **Settings → System → Logs**.

**Download diagnostics for a bug report.**
Go to **Settings → Devices & services → Ami Pod → ⋮ → Download diagnostics**. Your Ami Pod Key is removed from this file automatically. Read through it before sharing anyway.

## Privacy and security

- Your Ami Pod Key is stored only in your Home Assistant, in its config entries. It is never written to logs or diagnostics, and it is not part of this repository.
- The key is only ever sent to the Ami Pod service, `amipodbe.simpleapps.co.za`, over HTTPS.
- If you think your key has leaked, ask Ami Pod to revoke it and issue a new one, then update it as described in [Changing or renewing your Ami Pod Key](#changing-or-renewing-your-ami-pod-key).

## Removing the integration

1. Go to **Settings → Devices & services → Ami Pod → ⋮ → Delete**. This also removes the stored key.
2. If you installed it with HACS, remove **Ami Pod** in HACS. If you installed it manually, delete `config/custom_components/ami_pod`.
3. Restart Home Assistant.

## Disclaimer

This is a community integration and is not an official Home Assistant integration. Use it at your own risk. Ami Pod and its logo belong to their respective owners.

## License

[MIT](LICENSE)
