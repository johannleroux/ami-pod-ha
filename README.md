# Ami Pod for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/johannleroux/ami-pod-ha/actions/workflows/validate.yml/badge.svg)](https://github.com/johannleroux/ami-pod-ha/actions/workflows/validate.yml)

This custom integration brings your **Ami Pod** hot tub into Home Assistant. It gives you a **thermostat control** to switch between **Heat**, **Cool**, **Filter only** and **Off** and to set the target temperature. It also adds sensors for the water temperature, power, connection and more, which you can use on dashboards and in automations.

It uses the official **Ami Pod Integration API**.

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
- [Controlling your Ami Pod](#controlling-your-ami-pod)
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

Your Ami Pod Key is a personal access key for one pod, issued by **Ami Pod**. If you don't have one, ask your Ami Pod representative for an **Integration API key**.

Keys come with one of two access levels:

| Access | What you can do in Home Assistant |
|---|---|
| **Read and control** | See everything, and change mode, power and target temperature |
| **Read only** | See the sensors only. Changing a setting shows an error. |

To control your pod from Home Assistant, ask for **Read and control**. Keys are valid for one year.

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

Once the key is accepted, your pod appears under its name from the Ami Pod app, for example *My Hot Tub*, with its device and entities. If you have more than one pod, add the integration once for each pod, each with its own key. The cards in **Devices & services** then show each pod's name.

If you rename the pod in the Ami Pod app, Home Assistant picks up the new name the next time it restarts or reloads the integration, unless you've renamed it in Home Assistant yourself. Entity IDs stay the same, so your automations keep working.

## Options

To change how often Home Assistant asks Ami Pod for an update, go to **Settings → Devices & services → Ami Pod → Configure** and set **Update interval (seconds)**.

- Default: **60 seconds**
- Allowed range: **15 to 3600 seconds**

Shorter intervals give fresher values but send more requests to Ami Pod. The integration reloads automatically when you save.

## Controlling your Ami Pod

The integration adds a thermostat control named after your pod, as it's named in the Ami Pod app. For a pod called *My Hot Tub* it's `climate.my_hot_tub`. Add it to a dashboard with a **Thermostat** card.

| Mode in Home Assistant | What Ami Pod does |
|---|---|
| **Heat** | Heats the water to the target temperature (Ami Pod: *Hot*) |
| **Cool** | Cools the water to the target temperature (Ami Pod: *Cold*) |
| **Filter only** | Runs the filter only, without heating or cooling |
| **Off** | Switches the pod off |

- **Target temperature:** 1 to 45 °C in whole degrees. It can be set in Heat or Cool mode.
- When you leave **Filter only**, the pod goes back to the last target you used for Heat or Cool. The defaults are 38 °C for Heat and 15 °C for Cool.
- **Changes take about 15 to 30 seconds** to reach the pod. Home Assistant shows the new setting straight away and keeps showing it for up to 45 seconds while it waits for the pod to confirm. If the pod still hasn't confirmed by then, Home Assistant shows what the pod actually reports.
- **The pod can switch itself off.** The Ami Pod app's *Manage Runtime* settings stop heating after the **Max heating runtime**, which can be up to 24 hours. Home Assistant then shows the pod as off. That's the pod's own safety limit, not an error.
- Ami Pod allows **10 commands per minute**. A mode change can use up to three of them, so avoid automations that change settings very often.

You can also control the pod from automations, scripts or voice assistants with the standard `climate.set_hvac_mode` and `climate.set_temperature` actions.

## Entities

Besides the thermostat, the integration reads the Ami Pod **status** reply and creates one entity for each value in it:

| Value in the status reply | Home Assistant entity |
|---|---|
| `true` / `false` | **Binary sensor** (on/off) |
| A number | **Sensor**, with history graphs and long-term statistics |
| Short text, such as a mode or a timestamp | **Sensor** |

For a pod called *My Hot Tub* this gives you the entities below. Yours start with your own pod's name.

| Entity | Example | Notes |
|---|---|---|
| Water temperature | `sensor.my_hot_tub_water_temperature` | °C, with history graphs |
| Target temperature | `sensor.my_hot_tub_target_temperature` | °C. 0 means Filter Only. |
| Direction | `sensor.my_hot_tub_direction` | `hot` or `cold` |
| Power | `binary_sensor.my_hot_tub_power` | On or off |
| Filter only | `binary_sensor.my_hot_tub_filter_only` | On when only the filter runs |
| Online | `binary_sensor.my_hot_tub_online` | Connected or disconnected (diagnostic) |
| Last seen | `sensor.my_hot_tub_last_seen` | When the pod last checked in (diagnostic) |
| Firmware | `sensor.my_hot_tub_firmware` | Controller software version (diagnostic) |

The pod's name and firmware version also appear on the device page. Any new field Ami Pod adds later becomes a sensor automatically after you reload the integration. Field names containing `temp` show as temperatures in °C.

You can rename an entity, change its icon or hide it under **Settings → Devices & services → Entities**.

> **New fields:** if Ami Pod adds a new value to its status reply later, reload the integration (**⋮ → Reload**) to create an entity for it.
>

## Changing or renewing your Ami Pod Key

Keys are valid for one year. If Ami Pod issues you a new key, or your old key expires or stops working, Home Assistant shows a **Repair / Re-authenticate** notice under **Settings → Devices & services**.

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
        entity_id: sensor.my_hot_tub_water_temperature
        above: 37.5
    actions:
      - action: notify.notify
        data:
          message: "The hot tub is at {{ states('sensor.my_hot_tub_water_temperature') }} °C. Enjoy!"
```

**Heat the tub up on Friday afternoons:**

```yaml
automation:
  - alias: "Warm up the hot tub for the weekend"
    triggers:
      - trigger: time
        at: "15:00:00"
    conditions:
      - condition: time
        weekday: fri
    actions:
      - action: climate.set_temperature
        target:
          entity_id: climate.my_hot_tub
        data:
          hvac_mode: heat
          temperature: 38
```

**Alert if Ami Pod stops reporting:**

```yaml
automation:
  - alias: "Ami Pod offline"
    triggers:
      - trigger: state
        entity_id: binary_sensor.my_hot_tub_online
        to: "off"
        for: "00:15:00"
    actions:
      - action: notify.notify
        data:
          message: "Ami Pod has not reported for 15 minutes."
```

## Troubleshooting

**Ami Pod doesn't appear in *Add integration*.**
Make sure the folder is at `config/custom_components/ami_pod` (not nested one level deeper), restart Home Assistant, then refresh your browser.

**Changing a setting says Ami Pod refused the command.**
Your key is probably **Read only**. Ask Ami Pod to replace it with a **Read and control** key, then update it as described in [Changing or renewing your Ami Pod Key](#changing-or-renewing-your-ami-pod-key).

**"Too many requests to Ami Pod".**
Ami Pod allows 30 status checks and 10 commands per minute. Wait a minute. If it keeps happening, look for automations that change settings repeatedly, or raise the update interval.

**A change didn't show up.**
Changes take 15 to 30 seconds to reach the pod. If the setting jumps back after about 45 seconds, the pod didn't accept it. Check that it shows as **Online**.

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
