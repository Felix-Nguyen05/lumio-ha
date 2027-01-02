# Lumio Panel for Home Assistant

[Tiếng Việt](README.vi.md) · [Changelog](CHANGELOG.md) · [Reference: devices, functions, parameters, examples, limitations, troubleshooting](docs/reference.md)

Lumio Panel brings the Lumio wall panels into Home Assistant over your local network. Arrange devices on a panel, change its look, talk to the assistant, back up and update every panel, all from Home Assistant and without third-party cards.

| Home: what needs a look, what you use often, the rooms | The page of one panel: choose its look by picture |
| --- | --- |
| ![The Home page of the Lumio dashboard](docs/img/home-en.webp) | ![The page of one panel, with its screen, six groups of settings and the themes](docs/img/screen-en.webp) |

Pictures show a sample home.

**On this page:** [Features](#features) · [What's new](#whats-new) · [Requirements](#requirements) · [Install](#install-from-marketplace) · [Pair](#pair-a-panel) · [Dashboard](#lumio-dashboard) · [Backup and moving](#backup-a-new-panel-another-home-assistant) · [Assistant](#voice-assistant) · [Updates](#updates) · [AI home helper](#ai-home-helper) · [Troubleshooting](#troubleshooting)

## Features

The last column is the oldest Lumio Panel app that has the feature; – means no particular release. The **Lumio panels** page shows the version a panel runs, beside **App**; the newest one is on the [release page](https://github.com/Felix-Nguyen05/lumio-releases/releases). A row with a version that is not there yet has to wait for that version.

**Your home in Home Assistant**

| Feature | What it does | App |
| --- | --- | --- |
| [Home page](#lumio-dashboard) | Shows smoke, gas, water leaks, open doors, unlocked locks, low batteries and devices that are offline. Turns off the lights of a room or the whole home, with **Turn back on** if that was a mistake. | – |
| Often used | What your home switches most shows near the top of Home by itself, by the time of day. | – |
| [Smoke, gas and water alerts](#smoke-gas-and-water-alerts) | Every panel sounds and phones are told again and again, until somebody presses **I know**. | 1.2.1 |
| [Call for help](#call-for-help) | Somebody old or young holds a red button on a panel for 2 seconds; the other panels sound, phones are told, and the caller sees who has answered. | 1.2.2 |
| [Solar inverter](#solar-inverter) (experimental) | A Lumio panel reads one or more Luxpower inverters by itself, and Home Assistant gets every number about sun, grid and battery. | 1.2.1 |
| Rooms page | The lights, covers, air conditioners, fans, locks, gates and sensors of each room. Gates and doors open only when you hold the button for a second. | – |
| [Tuya devices at home](#tuya-devices-at-home-experimental) (experimental) | Tuya lights, switches, curtains, air conditioners and sensors take commands inside your home, not through Tuya's servers. | – |

**Looking after the panels**

| Feature | What it does | App |
| --- | --- | --- |
| [Lumio panels page](#several-panels) | Every panel in one place: which one is offline, too hot or has an update; brightness, volume and theme for all at once. | – |
| [A page for each panel](#the-page-of-one-panel) | All settings of a panel, named as on the panel, chosen by picture, with a search box. | – |
| [Copy settings](#several-panels) | Copies the layout, colour, screensaver and wallpaper of one panel to others, with undo for 7 days. | – |
| [Backup and a new panel](#backup-a-new-panel-another-home-assistant) | Home Assistant keeps copies of each panel. After a breakdown or a move to another Home Assistant you get the settings and the cards back. | 1.1.0 |
| [Maintenance mode](#maintenance-mode) | Locks a panel during repairs so nobody switches anything by mistake. | 1.2.0 |
| [Updates from Home Assistant](#updates) | Updates the ROM of a panel and this integration, with a link to what is new. | – |
| Update the integration from a panel | Updates the integration and restarts Home Assistant right on the panel, behind the PIN. | 1.2.1 |
| [Self test](#self-test-and-picture-of-the-screen) | Tries touch, speaker, microphone, camera, network and power in less than a minute, and shows at once what needs a look. | 1.2.1 |
| [Picture of the screen](#self-test-and-picture-of-the-screen) | To go with a report of a problem. PIN and password fields are covered. | 1.2.1 |
| Temperatures of the panel | Sensors for the processor, the inside of the case, the circuit board, the power chip and the Wi-Fi chip. | – |
| [Restart the whole panel](#restart-the-whole-panel) | Restart a panel from afar, with a button or in an automation. Repeated commands cannot keep it restarting. | 1.2.2 |
| [Live conversation](#live-conversation) | Talk back and forth with Gemini Live, answers almost at once, 30 voices to choose from. Off at first, charged to your Google key. | 1.2.2 |
| [Brightness of the camera](#brightness-of-the-camera) | In a dark room the camera of the panel takes in more light to notice who comes near; you can also set it by hand. | 1.2.2 |
| [Battery of the panel](#battery-of-the-panel) | For a panel that still has its battery: percentage, and whether it is charging. Off at first; only the panel itself can turn it on. | 1.2.2 |
| Reminder of an old Home Assistant | Versions before 2026.12.2 have critical security holes: **Repairs** says so and where to update. Panels with app 1.2.1 remind you too, once a week. | – |
| Guide page | Twelve things people ask most, with pictures and a button that opens the right place. Press the question mark at the top of the Lumio dashboard. | – |

**The look of a panel**

| Feature | What it does | App |
| --- | --- | --- |
| [Arrange cards](#put-cards-on-a-panel) | Choose which devices a panel shows, on which page and how large, with a preview beside it. | – |
| [Customize a tile](#a-tile-the-way-you-like-it) | Choose the controls, the parts, the picture, the name and the color of any tile, in Home Assistant or on the panel. | 1.2.2 |
| [A Solar tile of your own](#a-solar-tile-of-your-own) | Choose which numbers show, which one is largest and how the house looks, by dragging in Home Assistant or on the panel. | 1.2.1 |
| Cards of Lumio's own | Whole home, clock faces, the lunar calendar, a countdown to Lunar New Year and other holidays. | 1.2.0 |
| More kinds of cards | Lawn mowers, sirens, buttons, numbers, timers, people, calendars, to-do lists, doorbells and any sensor. | 1.2.1 |
| Tap to open full screen | Choose the groups or single cards that stay closed when touched by mistake. | 1.2.1 |
| [Lumio store](#lumio-store) | Download themes and sound sets; from 1.2.0 on also card sets, holiday sets and screensaver scenes. | 1.0.0 |
| [Screensaver](#screensaver), wallpaper, [colour](#theme-colour) | Five screensaver presets, your own photos, 16 accent colours. | – |

**Assistant and talking between rooms**

| Feature | What it does | App |
| --- | --- | --- |
| [Voice assistant](#voice-assistant) | Ask and command in Vietnamese or English; Lumio sets it up when you paste a free Google key. | – |
| [Timers](#timers) | Say "set a timer for 10 minutes": the panel counts down and rings, also while Home Assistant cannot be reached. | 1.2.1 |
| [Tell everybody at home](#tell-everybody-at-home) | Say "announce that dinner is ready": the other panels show it in large letters and read it aloud. | 1.2.0 |
| Choose the voice | One list of every voice you have, to hear before you choose. | – |
| Wake phrase | Say "Okay Nabu" or another ready-made phrase instead of pressing the button; with the Alkove engine you can type your own. Off until you turn it on. | – |
| [Messages](#messages-and-calls-between-rooms) | A line shows large on another panel until somebody touches **Got it**. | 1.2.0 |
| [Call a room](#messages-and-calls-between-rooms) | Talk from one panel to another; the sound stays in your home. | 1.2.1 |
| Read aloud | The action `lumio_panel.speak` reads a sentence on a panel. | – |

**Automations.** Nine blueprints are included (alarm, open door, away, good morning, night hours, wake on presence, screensaver by situation, end a conversation, update the integration), and the actions are listed in the [reference](docs/reference.md#actions).

## What's new

### 0.10.0

- **A button on the panel to call for help:** hold it for 2 seconds, and the other panels sound and the phones are told again and again, until somebody presses I know (app 1.2.2). [How to turn it on](#call-for-help)
- **Any tile the way you like it,** not only the Solar one: which rows of buttons show, their order, picture, name and color (app 1.2.2). [How to do it](#a-tile-the-way-you-like-it)
- **Battery level and charging state** of a panel that still has its battery, also for automations (app 1.2.2). [How to turn it on](#battery-of-the-panel)
- **Restarting the whole panel from Home Assistant** now works (app 1.2.2). [How to use it](#restart-the-whole-panel)
- **Live conversation with Gemini Live:** talk back and forth, choose the voice, and turn it on or off with one switch at the panel or in Home Assistant; off at first (app 1.2.2). [How to turn it on](#live-conversation)
- **Tapping a plug or switch card turns it on or off** instead of opening a large page; turn that back on if you liked it (app 1.2.2).

### 0.9.0

- **Smoke, gas, carbon monoxide and water alerts until somebody presses I know,** on every panel and phone (app 1.2.1). [How it works](#smoke-gas-and-water-alerts)
- **Timers by voice** (app 1.2.1, Home Assistant 2026.12). [What to say](#timers)
- **Tell everybody at home:** say it to one panel, and the others show it in large letters and read it aloud. [What to say](#tell-everybody-at-home)
- **An Assistant entity for each panel,** so automations know when somebody is talking to it.
- **Every number of one or more Luxpower solar inverters,** read by the panel itself (experimental, app 1.2.1). [How to connect](#solar-inverter)
- **A Solar tile you arrange yourself:** drag in battery percentage, voltage, discharge current and more (app 1.2.1). [How to arrange it](#a-solar-tile-of-your-own)
- **Customize the Solar tile in Home Assistant:** drag on a computer or phone and see at once how the tile will look on the panel (app 1.2.1). [How to do it](#a-solar-tile-of-your-own)
- **Your own house on the Solar tile:** pick one of eight, then its solar panels, battery box, car, day or night, the colors of its walls and roof, and how the power runs (app 1.2.1). [How to change it](#a-solar-tile-of-your-own)
- **Tuya devices inside your home network** (experimental). [How to add them](#tuya-devices-at-home-experimental)
- **A self test of the panel** in less than a minute, with the result on the page of the panel (app 1.2.1). [How to run it](#self-test-and-picture-of-the-screen)
- **A picture of the screen of a panel** to go with a report of a problem; PIN and password fields are covered (app 1.2.1). [How to take one](#self-test-and-picture-of-the-screen)
- **Counts of what you use, sent to Lumio only if you agree.** No device names, room names or speech.
- **A reminder while Home Assistant is older than 2026.12.2,** the release that closes critical security holes, in Repairs and on the panel (app 1.2.1). [Where to update](#troubleshooting)
- **Three more things with pictures on the Guide page:** connect a solar inverter, add Tuya devices, test a panel when something seems wrong.

### 0.8.1

- Homes with several panels: a panel no longer asks to be paired again when the router gives its address to another panel.
- Backup names two panels with the same name by their room, and says when the first copy is made.

### 0.8.0

- **Backups of every panel.** Home Assistant keeps copies by itself, each day and after every change. [How to use them](#backup-a-new-panel-another-home-assistant)
- **Moving to another Home Assistant** with one file; Lumio finds your devices again even when their entity IDs differ.
- **More kinds of cards:** calendars, timers, to-do lists, doorbells and any sensor (app 1.2.1).
- **Pick the voice of the assistant from one list, and hear it first.** [How to choose](#voice-assistant)
- **Choose which cards open full screen when tapped** (app 1.2.1).
- **Update the integration and restart Home Assistant right on the panel** (app 1.2.1).
- **Call another room from a Lumio panel** (app 1.2.1). [How to turn it on](#messages-and-calls-between-rooms)
- **See what is new before you update the ROM,** from the ROM update.

### 0.7.0

A page for each panel, settings copied and messages sent between panels, maintenance mode, an assistant that sets itself up after pairing, Often used, the Guide page, the Whole home card, the lunar calendar and a countdown, and sets for the holidays.

Every change and fix: [changelog](CHANGELOG.md).

## Requirements

### Required

| You need | Where to set it up | Without it |
|---|---|---|
| Home Assistant Core **2026.11.0 or later** and an administrator account. **2026.12.2** or later is better: older versions have critical security holes | **Settings → System → Updates** | The integration cannot be installed. |
| A Lumio Panel or the [Lumio Panel simulator](simulator/README.md) on the same local network as Home Assistant | [Pair a panel](#pair-a-panel) | Nothing to pair; the Lumio dashboard reports that no panel is connected. |
| Areas, with your devices assigned to them | **Settings → Areas** | The room card says "No areas configured"; devices without an area do not appear on it. |

**No third-party cards or add-ons are required** (no button-card, Mushroom, card-mod, layout-card…). The cards, dashboard strategy, theme and blueprints all ship inside Lumio Panel. `http`, `lovelace` and `media_source` are Home Assistant components and load automatically.

### Optional: install only what you want to use

Lumio Panel works without any of these; you only lose the feature named in the right-hand column.

| Feature | Install or set up | Without it you lose |
|---|---|---|
| New-release notice, one-tap update, **automatic update** blueprint | Install Lumio Panel from the **Marketplace** (not from a ZIP file) | No `update.lumio_panel` entity: Home Assistant shows no update notice and the automatic update blueprint cannot be used; update by hand from a ZIP. |
| Voice assistant on the panel | The **Google Generative AI** (Gemini) integration and a Google AI Studio API key; Lumio creates the assistant and Assist pipeline itself. If the key already has a Gemini entry of yours, Lumio only uses the agent there and never changes that entry | The panel reports that voice is not set up. Everything else works. |
| Fast spoken replies (0.2–0.8 s per sentence) | The **Google Translate text-to-speech** integration; not needed with **Piper** (below). [Choose a voice](#voice-assistant) from one list | Falls back to the Gemini voice, which is slower (about 3.5–4.6 s per sentence). |
| [Timers by voice](#timers) | Home Assistant **2026.12 or later** and the voice assistant above | No timers by voice. Everything else works. |
| Wake word | A wake word engine, for example the **openWakeWord** app through **Wyoming**; the questions after pairing install it on Home Assistant OS. There is no Lumio wake phrase yet, so "Okay Lumio" does nothing: pick one the engine already has, such as "Okay Nabu". | Wake word turns itself off; tap the microphone button to talk. |
| Spoken replies generated at home, not in the cloud | The **Piper** app through **Wyoming** ([guide](docs/voice-local.md)); the questions after pairing install it on Home Assistant OS | Home Assistant shows a warning; voice still runs through Google. |
| `lumio_panel.speak` on a panel that cannot speak by itself | Any text-to-speech engine in Home Assistant | The action fails with `tts_unavailable`. |
| Weather on the room card and in the screensaver preview | A `weather.*` entity (for example the built-in Met.no integration); Lumio uses the first one in alphabetical order | The weather line is empty and the temperature shows "–"; the preview uses sample values. |
| Air quality (AQI) line on the screensaver | A sensor with `device_class: aqi` | The AQI line is hidden. |
| Energy summary sent to the panel | An energy sensor (`device_class: energy`) chosen in the panel's **Configure** dialog, and **Recorder** enabled | No energy summary is sent; no error is raised. |
| Energy tiles on the panel (solar, grid, home battery, home use) | The **Energy** dashboard set up with power sensors, or sensors chosen in the panel's **Configure** dialog; **Recorder** for today's kWh | The tiles show that there is no data. |
| 24-hour graph and 7-day energy on the room card | **Recorder** / **History** (on in the default configuration) | The graph is empty. |
| Your own screensaver photos | Photos in Home Assistant's local media folder (`/media`) | You cannot pick your own photos; other media sources are not accepted. |
| Panel ROM updates over the network | Home Assistant can reach GitHub | No new versions are seen; the last downloaded release information is kept. |
| Automatic discovery when pairing | mDNS/zeroconf between the panel and Home Assistant | Enter the panel's IP address and port (default 8766) by hand. |
| [MQTT connection](#connect-via-mqtt-optional) | An MQTT broker (for example the **Mosquitto** add-on) and the **MQTT** integration | Nothing: MQTT is only a secondary link with 14 basic entities and no pairing, PIN, Wi-Fi or OTA. |
| **Lumio** dashboard | [Add it once](#lumio-dashboard) | No Lumio dashboard; the panel's device page and entities still work. |
| **Lumio** in Home Assistant's theme list | The `themes:` line in `configuration.yaml` ([shown here](#lumio-dashboard); there by default) | The Lumio dashboard still has the Lumio colours. |
| Alarm, door-open, away and greeting blueprints | Respectively: an alarm control panel; a door sensor; `zone.home` and people with location tracking; the voice assistant above | Only that blueprint cannot run; the others are unaffected. |

## Install from Marketplace

Use the button below to open Lumio Panel in Marketplace. If Lumio Panel is not there yet, add the repository with [Add from link](#install-before-catalog-approval). Without Marketplace, [install from a ZIP](#install-from-a-zip).

[![Open Lumio Panel in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Felix-Nguyen05&repository=lumio-ha&category=integration)

1. Open the button above and choose **Install** on the **Lumio Panel** listing. You can also find the listing by searching for **Lumio Panel** or **lumio-ha** in **Settings → Marketplace**.
2. If **Settings → Repairs** asks you to restart Home Assistant Core, complete the restart before pairing.

## Pair a panel

[![Open Devices & services in Home Assistant to pair Lumio Panel](https://my.home-assistant.io/badges/integrations.svg)](https://my.home-assistant.io/redirect/integrations/)

1. A new panel shows the code by itself in the Home Assistant step of its setup. On a panel already in use, touch the gear at the end of the left column, choose **Connections**, then touch **Pair with Home Assistant**. For the simulator, use the six-digit code shown in its terminal.

   ![The Connections page in the panel's Settings; 1 is Connections, 2 is Pair with Home Assistant](custom_components/lumio_panel/frontend/help/pair-open-en.webp)

2. Scan the panel's QR code if it shows one. You can also use the button above to open **Settings → Devices & services** and select **Add** on the discovered **Lumio Panel** card.
3. If Home Assistant asks for a code, enter the six digits shown by that panel (1 in the picture) and confirm. If it asks for an address, enter the host and the port at 2.

   ![The pairing box on the panel; 1 is the six-digit code, 2 is the host and the port](custom_components/lumio_panel/frontend/help/pair-code-en.webp)

4. The same dialog goes on with two questions, and Lumio does the rest:
   - **The room** the panel hangs in, and whether devices without a room go on its home page too.
   - **The voice assistant.** Paste a free Google AI Studio key, or choose **Not now**: everything else works without it. Say whether the panel should answer to "Okay Nabu", which keeps its microphone open while the screen is on; this is off until you turn it on. On Home Assistant OS, Lumio installs openWakeWord and Piper from the official app store and connects them.
5. The last page lists what works and what is missing, with a button that lets the assistant say a sentence on the panel and a link that adds the Lumio page to the sidebar.

Closed the dialog too early? Open **Configure** on the panel's entry and choose **Quick setup and check**.

Lumio Link v1 uses the panel's zeroconf advertisement to select the connection mode. The standard six-digit flow uses encrypted WebSocket (`tls=1`, WSS) and Home Assistant pins the panel's certificate. The LAN fallback (`tls=0`, signed WS) requires a pre-provisioned panel key. WS signatures authenticate messages. Other devices monitoring LAN traffic can read ordinary WS messages.

## Connect via MQTT (optional)

MQTT is off by default. Enable it on a panel with MQTT support to expose its sensors and everyday controls through an existing broker. Home Assistant discovers the panel through its built-in **MQTT** integration.

1. Connect Home Assistant's **MQTT** integration to your broker and enable discovery.
2. On the panel, unlock **Settings → Connections → MQTT** with the panel PIN and enable MQTT. Enter the broker hostname, port and credentials. Enable TLS if your broker uses it (typically port **8883**). For a self-signed certificate, enter its SHA-256 fingerprint.
3. Match the discovery prefix to Home Assistant's MQTT settings (default `homeassistant`). Select **Test connection**, then look for the panel under **Settings → Devices & services → MQTT**.

| | Lumio Link | MQTT |
| --- | --- | --- |
| Setup | Install **Lumio Panel** and pair directly with the panel. | Connect the built-in **MQTT** integration and the panel to the same broker. |
| Everyday use | Panel controls, sensors, notifications and the Lumio dashboard. | 14 discovered entities for sensors, everyday controls and notifications. Clients such as Node-RED can also use the topics. |
| Pairing, administration and OTA | Use the paired connection for setup, Wi-Fi, PIN, kiosk, Settings access and firmware updates. | Limited to the documented sensors and everyday controls. |

Lumio Link remains the primary connection. The same panel can use both connections. [MQTT topics, payloads and command examples](docs/mqtt.en.md) · [Offline simulator dump](simulator/README.md#dump-mqtt-payloads-offline)

## Install before catalog approval

Lumio Panel is not in the default Marketplace catalog yet, so you add its repository once.

1. Open **Settings → Marketplace → Add from link** and enter the full address `https://github.com/Felix-Nguyen05/lumio-ha`. Accept the Marketplace warning if shown and choose **Integration** if prompted.
2. If Marketplace asks to connect GitHub, follow its device-code prompt. This authorizes Marketplace to add the repository.
3. Choose **Install** on the Lumio Panel listing, complete any Core restart requested in **Settings → Repairs**, and [pair the panel](#pair-a-panel).

Marketplace replaced HACS in Home Assistant 2026.11. **Add from link** is the former HACS **Custom repositories** step and uses the same repository and release ZIP.

## Install from a ZIP

1. Use your local `lumio_panel.zip` or download it from a [published release](https://github.com/Felix-Nguyen05/lumio-ha/releases).
2. Extract its contents into `/config/custom_components/lumio_panel/`. Check that `manifest.json` is directly inside that folder.
3. Restart Home Assistant, then [pair the panel](#pair-a-panel).

For a local build, run these commands from the directory containing `hacs.json` to create `lumio_panel.zip`.

```text
python -I scripts/check_version.py v0.10.0
python -I scripts/package_release.py
```

The release ZIP also carries the Lumio automation blueprints. When Home Assistant starts, Lumio copies any missing ones to `/config/blueprints/automation/lumio_panel/`. Blueprints you already have, including edited copies, are left unchanged.

## Lumio dashboard

Lumio does not create or change dashboards by itself. Click **Add the Lumio page to the sidebar** on the last page after pairing, or in the notification about it: that adds one dashboard named Lumio, or opens the one you have. To add it by hand:

1. Open [Dashboards](https://my.home-assistant.io/redirect/lovelace_dashboards/) (**Settings → Dashboards**) and choose **Add dashboard**.
2. Under **Community dashboards**, choose **Lumio**. If it is not listed yet, reload the page.
3. Give it a title and save. It shows in the sidebar.

Without that entry in the list: choose **New dashboard from scratch**, open the new dashboard, then **Edit → ⋮ → Raw configuration editor**, and replace everything with:

```yaml
strategy:
  type: custom:lumio
```

The dashboard has these pages:

- **Home**: what needs a look, what you use often, your scenes, the rooms and what is on.
- **Rooms**: the devices of each room.
- **Lumio panels**: [all panels in one place](#several-panels), with backup and maintenance.
- **Devices**: [choose which cards a panel shows](#put-cards-on-a-panel). Administrators only.
- **Lumio store** (palette): [themes, sound sets, card sets, screensavers](#lumio-store). Administrators only.
- **Guide** (question mark): steps with pictures for what people ask most.

**What comes to Home by itself.** By default only devices with a room in Home Assistant come to the Home page of the panel and of the dashboard; smoke, gas, water leaks and alarms always do. To let every device in, turn on **Allow all** on the Lumio panels page. A Home page you have arranged stays as it is.

**Lumio theme.** Lumio writes one file of its own, `/config/themes/lumio_panel.yaml`, updates it with new releases and deletes it when you remove the last panel. It never edits your other theme files, and writes nothing if you already have a theme named `Lumio`. Home Assistant reads that folder only if `configuration.yaml` contains the lines below; the default configuration has them. Without them the Lumio dashboard uses the same colours built into its cards. Add them and restart if you want **Lumio** in Home Assistant's theme list, or if you edited the Lumio dashboard yourself (Take control). With `!include_dir_named` instead, Home Assistant cannot read this kind of file, so Lumio leaves it out. If you change that line to `!include_dir_named` later, delete `themes/lumio_panel.yaml` first; otherwise Home Assistant refuses to restart.

```yaml
frontend:
  themes: !include_dir_merge_named themes
```

**Upgrading from 0.5.16 or earlier.** The dashboard an earlier release created at `/lumio` and its **Lumio** sidebar entry stay as they are and keep working. The **Lumio dashboard** option is gone: edit or delete that dashboard in **Settings → Dashboards**, and hide the entry by editing your Home Assistant sidebar. After deleting the dashboard, restart Home Assistant and the entry goes too.

## Several panels

Open the **Lumio** dashboard, page **Lumio panels**.

![The Lumio panels page: things to do, brightness, volume, screensaver, touch sounds, theme and a message for all panels](docs/img/panels-en.webp)

- **To do** says which panel is offline, too hot, has weak Wi-Fi or an update.
- **For all panels** sets all of them at once: brightness, volume, screensaver, touch sounds, theme, sound set, screen on or off, and a message.
- **Each panel**, at the end of the page, has the buttons **Settings**, **Arrange tiles**, **Copy to…** and **Maintenance**.

**Copy the settings of one panel to others.** Press **Copy to…**, choose the panels and what to copy: layout, theme colour, screensaver, wallpaper. A preview says what will change. The name, room, volume, PIN, Wi-Fi and language of the other panels stay. **Undo** puts a panel back for 7 days; photos added on a panel that you agreed to delete do not come back.

## The page of one panel

**Visit** on the device page, or the panel in the **Lumio** dashboard, opens a page of its own: a picture of the panel that follows every change, the six groups of Settings on the panel, and the home screen, theme, wallpaper and screensaver chosen by picture. A search box finds a setting. People who are not administrators see only what they can change.

## Put cards on a panel

The **Devices** page of the Lumio dashboard lists every device in your home, whether it is on the panel and on which page. Press **Add** or **Remove**, check the preview beside it and save. With several panels, choose the panel at the top. Only administrators can change it.

It also works on the panel: touch the gear, choose **Look** (1), then touch **Open** (2). Drag a card to move it, or touch it to resize or remove it.

![The Look page in the panel's Settings; 1 is Look, 2 is the Open button of the screen editor](custom_components/lumio_panel/frontend/help/arrange-en.webp)

## Backup, a new panel, another Home Assistant

Home Assistant keeps copies of the settings and the cards of each panel, every day and after every change. The first copy is made about 10 minutes after the panel connects. Administrators find them on the **Lumio panels** page under **Backup**.

![The Backup section: each panel has Back up now and Restore; below are Download file and Open a file](docs/img/backup-en.webp)

- **A panel broke and you have a new one.** Pair the new panel and pick the old one in the list of panels it replaces. It gets the settings and the cards back in about a minute.
- **Moving to another Home Assistant.** Press **Download file**, then press **Open a file** on the same page over there. Lumio looks for the same device first, then for its name and room. A preview says what was found and what was not, so you can choose before you restore.
- **Changed your mind.** **Undo** puts the panel back as it was before the restore.

The file holds the names of your devices and rooms. It has no PIN, Wi-Fi password, access token or assistant key, and no photos added on the panel itself. What needs your consent, such as the wake phrase, is not turned on by a restore.

## Voice assistant

1. Open **Configure** of the panel, choose **Quick setup and check** and paste a free Google AI Studio key. Lumio creates the assistant; on Home Assistant OS it also installs openWakeWord and Piper.
2. Touch the microphone on the panel and speak, for example "turn off all the lights".

   ![The main screen of Lumio; 1 is the microphone button in the left column](custom_components/lumio_panel/frontend/help/talk-en.webp)

3. For another voice, open the page of the panel, **Sound**, **Voice of the assistant**. Press **Listen** to hear a voice on your phone or computer, and touch it to choose it. **Automatic** uses the fastest voice you have. A Gemini voice sounds more natural, but answers a few seconds later and counts towards the limit of your Google key.
4. To call it by voice, turn on the wake phrase and pick a ready-made one such as "Okay Nabu". The panel's microphone is then open while its screen is on. With the [Alkove](https://github.com/alkove-ai/alkove) engine through **Wyoming** you can type a phrase of your own, of two syllables or more; Lumio does not install that engine for you yet.

Unlocking and opening doors and gates by voice is off by default. An administrator turns it on for each panel and chooses the devices. Details: [voice assistant](docs/automation-voice.en.md) · [voices made at home](docs/voice-local.md).

### Live conversation

With Gemini Live you and the assistant talk as on a telephone: it answers almost at once, listens again right after, and stops when you touch the screen. It still turns on lights, plays music and does the other commands of the home; locks, doors and gates follow the setting above.

It is the same assistant with one more switch. Turn it on in any of these places and the others follow:

- In Home Assistant: the page of the panel, **Sound**, **Speech and assistant**.
- On the panel: **Settings › Sound › Voice assistant**, or the **Live conversation** tile in the pull-down (touch the pencil to add it).
- In automations: the **Live conversation** switch of the panel, once somebody has agreed the first time.

It is off at first, and turned on for each panel. While it is on, the microphone button and the wake phrase both start a live conversation. The **Conversation voice** follows that of the assistant, or is one of 30 you choose and can hear first. Good to know:

- **Your speech goes straight to Google** during a conversation, with the names and states of the devices shared with Assist. With a free key Google may use this to improve its products, and people may read it. Google allows it only for people aged 18 or over; leave it off on a panel that children use.
- **It is charged to your Google key**: an estimated 0.02 to 0.04 USD for a short talk, at the price Google published on 2 January 2027. Lumio allows 5 minutes for each conversation and 30 minutes a day for the whole home.
- When Google cannot be reached, or the minutes or the limit of the key are used up, the standard assistant answers instead, and you need not say it again.
- Needs app 1.2.2. On an older one these two settings are not shown.

## Timers

The panel you speak to is the one that counts and rings:

- "Set a timer for 10 minutes", "set a timer for 1 hour and 30 minutes".
- "Set a 20 minute timer for pizza" gives it a name, for when several run at once.
- "Add 5 minutes to the timer", "how long is left", "pause the timer", "cancel the timer".

The countdown stands at the lower edge of the main screen. Touch it to see all timers, to pause or to cancel. When the time is up the panel lights up and rings until somebody touches **Stop**, for 3 minutes at most; if nobody does, a line stays in the notices.

![Left: the countdown at the lower edge of the main screen. Right: the Time is up page with Stop, +1 min and +5 min](docs/img/timer-en.webp)

Each panel has a **Timers** entity for your automations. Timers survive a lost connection and a restart of Home Assistant or of the panel. Needs app 1.2.1 and Home Assistant 2026.12 or later.

## Tell everybody at home

Say it to the panel next to you. The others show it in large letters and read it aloud:

- "Announce that dinner is ready", "tell everyone we leave in ten minutes".
- "Announce in the kitchen that I will be late" for one room only.

![The panel in the living room shows the message from the kitchen in large letters, with Reply and Got it](docs/img/broadcast-en.webp)

In automations use the action **Tell everybody at home**, for example when the washing machine is done:

```yaml
action: lumio_panel.broadcast
data:
  message: The washing machine is done
```

Each panel reads in the voice of its own assistant. It waits while somebody is talking to the assistant there, and only shows the text during a call. Voice assistants of other makers that can announce read it too. To say it you need the voice assistant; the receiving panel needs app 1.2.0 or later for large letters.

Each panel with an assistant has an **Assistant** entity that tells whether it is idle, listening, processing or responding.

## Messages and calls between rooms

**Messages.** Type a line on a panel or on the Lumio panels page. It shows large on the other panel until somebody touches **Got it** or **Reply**. If nobody has read it after 10 minutes, the screensaver comes on, and the message is back when the screen is touched. During quiet hours it waits without a sound. Lumio does not keep the text. The receiving panel needs app 1.2.0 or later; an older one shows an ordinary notification.

**Calls.** Turn them on under **Settings › Connections** on both panels; they are off by default. Call from the pull-down, from the **Call a room** card, or tell the assistant "call the kitchen". The microphone over there opens only after somebody answers. The sound goes through your own Home Assistant, is not kept and does not leave your home. Both panels need app 1.2.1 or later.

## Lumio store

Open it with the palette at the top of the Lumio dashboard. It has themes, icon sets and sound sets; with app 1.2.0 or later also card sets, screensavers and a **Seasons** section for the holidays. Try one, use it on one panel or in the whole home, and press **Undo** if you do not like it. Everything comes from the public [lumio-themes](https://github.com/Felix-Nguyen05/lumio-themes) repository. Locks, alarms and smoke, gas and water leak warnings always keep the panel's own look. Only administrators can open the store.

## Smoke, gas and water alerts

When a smoke, gas, carbon monoxide or water sensor goes off, every Lumio panel lights up and sounds, also from the screensaver and in quiet hours. Phones with the Home Assistant app are told again and again, with an **I know** button. On the panel, (1) says what it is, where, and since when; touch **I know** (2) to end the alert for the whole home.

![The smoke alert; 1 is where it is and what to do, 2 is the I know button](custom_components/lumio_panel/frontend/help/hazard-en.webp)

**I know** only ends the noise. It does not mean that the danger is over. A sensor that is quiet for more than a minute and then goes off again starts everything again.

Choose the sensors and the phones, and try it, on the **Lumio panels** page under **Smoke, gas and water alerts**; only administrators can change it. Every sensor of these kinds is on by default, except rain and plant sensors. Turn a single panel off under **Settings › Sound** on that panel. Needs app 1.2.1 or later; an older panel shows one red notice.

Lumio repeats what the sensors tell Home Assistant. It does not replace smoke alarms that sound by themselves.

### Call for help

Turn on **Call for help button** under **Settings › Connections › Calls and help** on a panel, for example in the room of an elderly person or a child. That panel gets a red button on the side bar and in simple mode. Hold it for 2 seconds: the other panels sound and the phones are told again and again, until somebody presses **I know**. Whoever called sees on the panel who has answered; after a call by mistake, touch **I am fine, cancel**.

- The panel says plainly how many panels and phones the call was sent to. When nobody could be told, or Home Assistant cannot be reached, that panel itself sounds and keeps sending.
- The phones are those chosen under **Smoke, gas and water alerts** on the **Lumio panels** page. Turning the smoke alerts off does not turn calls for help off.
- The button only tells your family. It does not call the emergency services.
- Needs app 1.2.2 or later on the panel with the button. Older panels still show one red notice.

## A tile the way you like it

Every kind of tile can be changed one by one: what it shows, its controls and their order, its picture, its name and its color.

![The Customize dialog for an air conditioner: on the left the tile as the panel draws it, on the right its controls, numbered in their order](docs/img/card-en.webp)

**In Home Assistant** (administrators):

1. Open the Lumio dashboard, page **Devices**, and choose the panel at the top.
2. In the list of cards on the page, touch the card, then press **Customize this tile**. The same button is in the detail of any device that is on the panel.
3. Press **Done**. The tile on the panel changes at once.

**On the panel:** hold the tile to edit the screen, press **Edit**, then **Customize**.

| Tab | What you choose | For |
| --- | --- | --- |
| **Controls** | Which rows of buttons show and in what order. Tap to add or remove, drag a row on the tile to move it. | Lights, air conditioners, fans, humidifiers |
| **On the tile** | What to show or hide: the picture, the second line, the round button, the slider, the chart, the hourly forecast and so on. An air conditioner shows the room temperature or the set one in large; a sensor has 0 to 3 decimals. | Every other kind, also the clock, the weather and the whole home |
| **Picture** | One of 24 pictures, such as a kettle, a pump, a fridge or an altar. | Switches and plugs |
| **Name and color** | A name and a color for this panel only. Home Assistant keeps its own. | Names for every device; colors for switches, covers, sensors, scenes and other tiles whose color says nothing by itself |

![Picture: what is plugged into the switch, such as a kettle](docs/img/card-picture-en.webp)

- **Default**, above the tile, takes it back to how Lumio draws it.
- The tile in Home Assistant is drawn by the panel itself, so the panel has to be online to show it.
- A choice goes with the device, on every page of that panel. Another panel has choices of its own.
- A tile with an alarm, or one that is offline, shows everything again until it is over. A switch for a door, a gate or a garage keeps its picture and its one-second hold.
- In automations use the action **Customize cards** (`lumio_panel.set_card_look`).

Needs app 1.2.2 or later.

## A Solar tile of your own

Choose which numbers the **Solar** tile shows, which one is large, and in what order, with a house that looks like yours.

![The Customize dialog in Home Assistant: on the left the tile as it is on the panel, on the right the numbers to tap or drag in](docs/img/solar-en.webp)

**In Home Assistant** (administrators):

1. Open the Lumio dashboard, page **Devices**, and choose the panel at the top.
2. In the list of cards on the page, touch **Solar**, then press **Customize this tile**. Opening **Solar** in the list of devices shows that button too. If the tile is not there yet, press **Add** first and save.
3. When it looks right, press **Done**, then **Save to panel**. The tile on the panel changes at once.

**On the panel:** hold the tile to edit the screen, press **Edit**, then **Customize**.

Both work the same way:

- **Tap** a number to add it, tap again to take it off.
- **Drag** a number onto the tile, or from one place to another. Drop it on the large place to make it the large one. Drag it off the tile to remove it.
- **Battery**, **Flow**, **Solar** and **House** at the top are ready-made tiles to start from. A larger tile has room for more numbers, up to nine.

You can show the battery percentage, its voltage, charge or discharge current and power, solar, home use, the grid, a drawing of the power flow, and today's kWh. A number without a sensor in your home stays grey.

**Your own house.** Press the ready-made tile **House** at the top, or add **House** from the numbers; the tile must be 2×2 or larger. More tabs then show beside Numbers:

- **House type:** eight houses, from a 3-storey townhouse to an apartment.
- **House details:** solar panels, battery box, power pole, electric car, day and night, and the tone of the colors. Tap one to change it. *As in your home* follows your sensors.
- **Power lines:** light runs along them the way the power goes, faster with more power. Choose light trails, dots, arrows or dashes, or let them stand still; their speed, style and thickness; and the icons at their ends. The drawing of the power flow has the same choices.
- **Colors:** seven for the walls, seven for the roof, and one for each power line.

![Power lines: motion, speed, line style and thickness; light runs along the lines of the house on the left](docs/img/solar-lines-en.webp)

On the panel, the lines move while somebody uses it and rest half a minute later. They also rest while the panel is hot.

These change the picture only, never the numbers.

**Voltage and current of the battery.** Lumio looks for both on the device of the battery in your Energy dashboard. If it finds none or the wrong ones, open **Configure › Energy sensors** and pick them. Without a current sensor, the panel works it out from power and voltage and writes ≈ in front.

Needs app 1.2.1 or later.

## Solar inverter

**Experimental.** Lumio has not been tried with a real inverter yet. Compare the numbers with the screen of the inverter before you rely on them.

Connect a Luxpower inverter right on a Lumio panel:

1. Open **Settings › Home devices › Solar power** and touch **Add inverter**.
2. Enter the serial numbers on the label of the Wi-Fi dongle and on the label of the inverter, and give it a name.
3. Touch **Find and read**. The panel must be on the same Wi-Fi as the inverter.
4. Compare the numbers with the screen of the inverter. If they match, touch **Save**.

![The Connect an inverter page on the panel: the two serial numbers, the address and the name on the left, how to connect on the right, Find and read at the top](docs/img/inverter-en.webp)

The panel reads the inverter over your home network, and Home Assistant gets a device with the name you gave it by itself:

- **Power** of the sun, each string, the grid, the battery, the house and the backup output.
- **Battery:** level, capacity, voltage, current in and out, health, temperature.
- **Energy** today and since the inverter was installed: produced, bought, sold, charged, discharged, used by the house.
- **Grid and inverter:** voltage, frequency, inside temperature, status, fault code, warning code.

New numbers come every 30 seconds at most. Grid power is positive when you buy and negative when you sell. Battery power and current are positive when the battery gives and negative when it charges. Lumio works out the current of the battery and what the house uses; the inverter does not measure them. Parts your inverter does not have, such as a third string or a second phase, do not show.

**For the Energy dashboard of Home Assistant,** open its configuration and choose these sensors.

| Item | Energy | Power |
| --- | --- | --- |
| Grid | Consumed: Grid · Total bought. Returned: Grid · Total sold | Grid · Power |
| Solar | Solar · Total since installed | Solar · Power |
| Home battery | Going in: Battery · Total charged. Coming out: Battery · Total discharged. Charge level: Battery · Level | Battery · Power |

**Homes with more than one inverter:** enter each one on the same panel, up to 10. Each is a device of its own in Home Assistant. The energy tiles on the panel show the whole home: sun, grid, charge and discharge are added up; the battery level counts each battery by its capacity, or is the average when a capacity is not known. When an inverter stops answering, the tiles say which one is missing and leave out what cannot be worked out. In the Energy dashboard, add the sensors of each inverter as an item of its own. The other panels add up no more than 4 grid and 4 battery items.

If bought or sold energy is twice what your meter says, the inverters measure the same spot. Then choose one of them under **Grid power of the home** on the panel, and add only the grid sensors of that one to the Energy dashboard.

Enter each inverter on one panel only: its Wi-Fi dongle serves one device at a time. The other panels show their energy tiles from the Energy dashboard above. When that panel stops reading an inverter, its sensors become unavailable, and you can delete the device on its page.

Needs app 1.2.1 or later and a Wi-Fi dongle with the label E-WIFI. One that says E-WIFI ENC cannot be read this way. Lumio only reads: it changes no setting of the inverter, and it does not send the serial numbers of the inverter to Home Assistant.

## Tuya devices at home (experimental)

Lumio runs Tuya devices inside your home network. Commands do not go through Tuya's servers, and you need no other integration. Without the internet they still work.

This is **experimental**: so far it ran with simulated devices, not with enough real ones. Nothing runs until you add an account.

**To add it** you need at least one paired Lumio panel, and the Smart Life or Tuya Smart app on your phone.

1. Open **Settings → Devices & services → Lumio Panel**, press the button to add, and choose **Tuya devices at home**.
2. In the Tuya app, open **Me › gear › Account and Security › User Code**, and enter that code in Home Assistant.
3. In the Tuya app, press **+**, choose **Scan**, scan the code shown and confirm. Go back to Home Assistant and press **Submit**.
4. The last page says which devices are ready, which ones are not on your network yet, and which kinds are not supported.

**Or do it on a Lumio panel.** From Lumio Panel app 1.2.1, open **Settings › Home devices › Tuya devices** on the panel. There you scan the code to add devices, see which ones are connected and which do not answer, look for them on the network again, rename them and choose their room. Scanning asks for the Settings PIN if the panel has one. The panel gets names, rooms and states only; the keys stay in Home Assistant. Remove the account in Home Assistant.

![The Tuya devices page in Settings on the panel, with Scan to add](docs/img/tuya-en.webp)

Lumio reads the key of each device once and then signs out of the Tuya account. The keys stay in your Home Assistant; they are not in logs, diagnostics or reports. After buying or pairing a device again, open the Tuya entry, choose **Reconfigure** and scan once more, or press **Scan again** on the panel.

| Runs at home | Stays in the Tuya app |
| --- | --- |
| Lights, switches, plugs, curtains, garage doors, air conditioners, sensors on mains power; sensors behind a Tuya hub | Cameras, door locks, infrared, robot vacuums, Wi-Fi sensors on batteries, Bluetooth-only devices |

Good to know:

- **The devices themselves still report to Tuya's servers.** To stop that, block their internet access on your router. The Tuya app then no longer controls them; Lumio still does.
- Turn LocalTuya or Tuya Local off first: most devices accept one connection only.
- With Home Assistant's own Tuya integration beside it, every device shows twice.
- The devices must be on the same network as Home Assistant. Lumio does not find them on a guest network or a separate VLAN.
- Fans turn on and off; their speed is not there yet. Smart breakers show on their device page only, so that "all off" never cuts the power of the house.
- If a curtain runs the wrong way, change the direction of its motor in the Tuya app.

## Maintenance mode

On the **Lumio panels** page, press **Maintenance** at the panel, say why and for how long. The panel then shows only that it is under maintenance; smoke, gas, water leak and alarm warnings and the doorbell still show. End it there, or touch **End maintenance** (1) on the panel and enter the Settings PIN, which also works without Home Assistant. Needs app 1.2.0 or later.

![The maintenance page on the panel; 1 is End maintenance](custom_components/lumio_panel/frontend/help/maintenance-en.webp)

Automations use the **Maintenance mode** switch or the action `lumio_panel.set_maintenance`.

## Self test and picture of the screen

**Self test.** Somebody in front of the panel opens **Settings › Panel and updates › Device info**, scrolls down to **Self test** and touches **Start**. You swipe over the whole screen, the panel plays three beeps and opens the microphone and the camera for some seconds, then looks at Wi-Fi, Home Assistant, power and temperature by itself. Sound and pictures are neither kept nor sent.

![The Self test page on the panel: Start on the left, the eight parts it tries on the right](docs/img/self-test-en.webp)

The result is on the panel and in Home Assistant: open the page of the panel, **Panel and updates**, tab **Check-up**.

**Picture of the screen.** In the same **Check-up** tab, an administrator presses **Take a picture**, then **Download**, to go with a report of a problem. PIN entry, pairing codes and password fields are covered before the picture leaves the panel, and the panel tells whoever stands in front of it. Home Assistant keeps only the last picture, in memory.

Needs app 1.2.1 or later.

## Restart the whole panel

If a panel is slow or something looks odd, an administrator opens [its page](#the-page-of-one-panel), goes to **System › Maintenance and restart** and presses **Restart** in the row **The whole panel**. The panel turns off and is back in about a minute, with its settings as they were. In an automation, use the action `lumio_panel.reboot` or the **Admin · Reboot panel** button of the panel.

The panel refuses, and Home Assistant says why, when:

- It was started less than 5 minutes ago. An automation with a mistake in it can therefore not keep a panel restarting.
- It is installing an update.
- An alarm or a call for help is going on.

If the panel is away, Home Assistant gives an error at once. The command is not kept to be sent later. For a regular restart, turn on **Restart by itself at night** in Settings on the panel.

Needs app 1.2.2 or later. For an older panel the button is greyed out.

## Brightness of the camera

Leave the brightness of the camera on **Auto**, or choose **Manual** and one of five levels. The camera has no infrared light, so in complete darkness it sees nothing.

Set it on [the page of the panel](#the-page-of-one-panel), under **Display › Camera and sensor**, or on the panel itself, under **Settings › Display › Sensor**. A change in one place shows in the other. The level also counts for the pictures sent to Home Assistant.

| Level | When to use it |
| --- | --- |
| Darkest | The camera faces strong sun. |
| Darker | The camera faces a window and the picture glares. |
| Normal | As the camera works by day. |
| Brighter | A room with little light. May glare by day. |
| Brightest | A very dark room. Slower pictures, and fast movement blurs. The panel needs ROM 1.2.2. |

In an automation, use the two entities **Camera · Brightness** and **Camera · Manual level**. A level chosen while the camera is on Auto is only kept for later; it does not switch to Manual.

Needs app 1.2.2 or later.

## Battery of the panel

For a panel that still has its battery. At the panel, open **Settings › Panel and updates › Power and heat**, turn on **Show the panel battery**, read the fire warning and enter the PIN. Home Assistant cannot turn it on for you.

While it is on, Home Assistant has three more sensors for that panel. The **Lumio panels** page and the page of the panel, under **Panel and updates › Power and heat**, show the battery too.

| Sensor | What it tells |
| --- | --- |
| Battery level | The percentage. |
| Battery status | Charging; full; plugged in, not charging; on battery; no battery found. |
| Battery charging | On while the battery is charging, handy for automations. |

Turn it off at the panel and the three sensors leave Home Assistant. This only shows the numbers; it does not make the battery safer. Leave it off where a power circuit replaced the battery: the panel cannot tell the two apart and the level would be wrong.

Needs app 1.2.2 or later.

## Entities

| Entity | What it does |
| --- | --- |
| Light | Turns the backlight on or off and adjusts brightness. |
| Sensors | Screen state, last boot, power source and five temperatures of the panel, and its [battery](#battery-of-the-panel) if that is turned on at the panel. The Wi-Fi signal diagnostic is disabled by default. |
| [Timers](#timers) | The timers that run on that panel. See them and use them in automations. |
| [Assistant](#tell-everybody-at-home) | Whether the assistant of the panel is waiting, listening, working or answering. |
| Binary sensor | Panel motion detection. |
| [Solar inverter](#solar-inverter) | One device for each inverter that the panel reads. |
| Buttons | Wake the screen, restart the app, [restart the whole panel](#restart-the-whole-panel), and take a picture of its screen (administrators, with an app that can). |
| Image | The last picture of the screen. PIN entry and password fields are covered. Kept in memory only. |
| Notify | Sends a message and optional title to the panel. |
| Updates | Firmware update entities for the Lumio app and the ROM. The Lumio Core entity only shows the installed version: Core is updated together with the ROM. |
| Selects | Theme, accent colour, wallpaper, layout and screensaver scene. Panels with a customizable screensaver add its preset, background and clock. |
| Switches and numbers | Screensaver, touch sounds, maintenance mode, simple mode, the microphone button on the panel; volume, idle delay, photo interval, and the blur and dimming of the wallpaper. |
| Camera | Panel camera snapshots, upright and wider than high, also with the screen flipped 180° (app 1.2.2), with a camera switch, mode select, frame-rate number and [brightness](#brightness-of-the-camera). |
| Media player | Panel speaker for TTS and audio. |
| Event | Panel touch: card tapped, scene activated, unlock held or page changed (panels that report touches). |
| Diagnostics | Wi-Fi network, Settings visibility, PIN status, kiosk lock state and the result of the last self test. |

Settings and diagnostics depend on what the panel firmware supports. Names follow the Home Assistant language and start with their group, such as "Screensaver · Clock". [Full list](docs/reference.md#supported-functions). Entities become unavailable if the panel disconnects and recover when it reconnects.

## Screensaver

On panels that support it, **Screensaver** on [the page of the panel](#the-page-of-one-panel) edits it: five presets with a live preview, an animated scene picked from a grid of previews, five clock styles on panels that support them, colour or photos (upload or pick from Media, up to 24), the blocks shown and where, and the day and night look. Details: [reference](docs/reference.md#screensaver).

![Screensaver presets with a live preview](docs/img/screensaver-presets.png)

## Theme colour

Panels with a Lumio app that supports it add **Theme · Colour** (16 colours), **Hue shift** and **Lightness** (−100 to 100). Picking a colour resets both numbers. The panel keeps the colour readable, so a number may settle near the value you set. The Lumio room card follows the panel's colour; older panels keep amber.

## Panel actions

Use the **Lumio** dashboard or Home Assistant actions to read a message aloud (`lumio_panel.speak`), show or hide panel Settings (`lumio_panel.set_settings_visible`), lock or temporarily unlock kiosk mode (`lumio_panel.set_kiosk`), or require a new PIN at the next Settings visit (`lumio_panel.reset_pin`). Settings visibility, kiosk and PIN controls require an administrator.

To set a PIN or change Wi-Fi, an administrator opens **Configure** for the panel and selects the corresponding form. Keep someone at the panel to confirm Wi-Fi changes within 30 seconds. If the panel cannot reconnect to Lumio Link within 90 seconds after switching, it restores the previous network.

## Updates

- **Home Assistant integration** — Installed from the Marketplace, Lumio Panel has an update entity (usually `update.lumio_panel`): when a new release is out, Home Assistant shows it in **Settings → Updates** with a badge in the sidebar. Install it there, then restart Home Assistant when prompted. To install new releases automatically, create an automation from the blueprint **Lumio · Auto-update the integration** (`auto_update.yaml`): pick the update entity, the time (default 03:00) and whether to restart Home Assistant and send a notification. It is off until you create it; a failed install is reported with a short reason and never restarts Home Assistant. It skips the run while Home Assistant creates, receives or restores a backup (Backup integration's **Backup Manager state** sensor, found even if renamed; without the Backup integration, which Home Assistant sets up by default, this check cannot block) or installs another update. A manual ZIP install has no update entity, so it is neither announced nor updated automatically: replace the integration files with the new release ZIP contents and restart Home Assistant, or switch to the Marketplace install.
- **Lumio panel updates** — From ROM 1.0.0 on, a panel takes a new ROM over the network, V1s and P1 (4G) alike, and keeps the data on it. When a new release is out, the **ROM** update entity of the panel shows it in **Settings → Updates**; install it from there, or update on the panel itself from its Updates page. The [roadmap](docs/roadmap.md) says which models were tested on a real device. The panel restarts by itself while it installs, so keep it powered. The Lumio app and Lumio Core come with the ROM; updating the app alone over the network on the Stable channel is not open yet. The panel checks the manifest signature, package SHA-256 and signing certificate before installing. Home Assistant looks for a new release when it starts and every 6 hours, downloads the ROM (about 300 to 700 MB) only when a panel needs it, keeps it out of your backups, and shows a repair if the disk is too full. A panel with a ROM older than 1.0.0 is installed by cable with LumioFlasher.

In the Lumio Panel entry's **Configure** options, **stable** is for normal use. The **beta** channel is for test devices. Panels that support it follow this choice, and the channel can then no longer be changed on the panel. With the **GitHub token** field empty, the integration uses the public [firmware mirror](https://github.com/Felix-Nguyen05/lumio-releases). If you have access to the private firmware repository, enter a fine-grained GitHub token limited to `Felix-Nguyen05/lumio-panel` with only **Contents: Read** under repository permissions. Save with the field empty to switch back to the mirror.

## Roadmap

Current version: **0.10.0** · [release notes](https://github.com/Felix-Nguyen05/lumio-ha/releases) · [full roadmap](docs/roadmap.md)

| 🔨 Now | ⏭️ Next | 💡 Later |
|---|---|---|
| Default Marketplace (HACS) catalog listing | Previews read the panel's own sensors | Doorbell and gate pop-up |
| Trials with real Tuya devices and real Luxpower inverters | | Time-of-day backgrounds |
| | | Pairing by the QR code on the label of the panel |

Each fix ships as its own version as soon as it passes its tests. Recent releases, a timeline and how we ship are in the [roadmap](docs/roadmap.md).

## Try the simulator on a PC

From the `lumio-ha` repository root, prepare a Python 3.14 virtual environment for the simulator if you do not already have one with its dependencies. [Simulator options](simulator/README.md)

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r simulator/requirements.txt
```

Start the simulator in an interactive PowerShell terminal.

```powershell
.\.venv\Scripts\python.exe simulator/lumio_sim.py
```

On the Windows private-network firewall profile, allow the simulator's inbound TCP port **8766** and mDNS traffic on UDP **5353**. Open the discovered panel in Home Assistant and enter the terminal's six-digit code. Press Ctrl+C to stop the simulator.

## Remove Lumio Panel

1. Keep the panel online. In **Settings → Devices & services → Lumio Panel**, open the menu for the panel's configuration entry, choose **Delete**, and confirm. If the panel was offline, clear its old pairing on the panel before pairing it again.
2. To remove the software, delete any remaining Lumio Panel entries and uninstall **Lumio Panel** from **Settings → Marketplace**. For a ZIP install, remove `/config/custom_components/lumio_panel/` instead. Restart Home Assistant Core after manual removal or when Marketplace prompts you.
3. Delete the Lumio dashboard in **Settings → Dashboards**, including the one an earlier release created. Lumio leaves it to you, and without the integration it only shows an error.

## AI home helper

Paste one sentence into an AI assistant that runs on your own computer, such as Claude Code, Codex, Antigravity, Gemini CLI, Copilot CLI or Cursor. It checks Home Assistant, explains problems in plain words, and fixes only what you answer with **Agree**.

**[Download the Lumio helper (.zip)](https://github.com/Felix-Nguyen05/lumio-ha/raw/main/skills/lumio.zip)** · always the newest version · [step-by-step guide with pictures](https://lumio.felixnguyen.tech/en/ai-assistant/)

The quickest way is to paste this into your assistant:

```text
Download https://github.com/Felix-Nguyen05/lumio-ha/raw/main/skills/lumio.zip, unzip it as the folder lumio inside your skills folder on this computer, read the SKILL.md inside, then ask me what I would like to do.
```

To install it yourself: unzip it, copy the folder `lumio` into your assistant's skills folder, start the assistant again and type `/lumio`.

| Assistant | Skills folder, inside your user folder |
| --- | --- |
| Claude Code | `.claude/skills` |
| Codex, Gemini CLI, Copilot CLI, Cursor | `.agents/skills` |
| Antigravity | `.gemini/config/skills` |

Call it with `/lumio`, followed by what you need:

| You type | What it does |
| --- | --- |
| `/lumio` | Asks what you would like to do. A look at the whole home comes first; after that it suggests what to do next |
| `/lumio look at my whole home` | Finds errors, lost devices and low batteries. It only looks and changes nothing |
| `/lumio the kitchen panel is too bright at night` | Opens a sketch of the new brightness for that panel; it changes after you agree |
| `/lumio the energy card is empty` | Finds the reason and offers to fix it |
| `/lumio my panel is plugged into this computer, please check it` | Opens a request page; once you agree, it reads how the panel is over the cable |

In Codex type `$lumio`. Where there are no slash commands, just type `lumio`. Coming from version 1.0.0, update when it asks, and it will offer to turn on `/lumio`.

What it does:

- **Check and fix.** Every problem has an **Agree** and a **Decline** button. Changes that are hard to take back are preceded by a backup. Afterwards a notification in Home Assistant lists what was changed.
- **Lumio Panel.** Install, update, pair a panel, and update at night at the hour you choose.
- **Energy.** Choose the sensors for the Energy dashboard and the cards on the panel.
- **Solar tile.** Arranges the numbers and the house on the tile the way you want (app 1.2.1).
- **Any other tile.** Changes the controls, the picture of a switch, the name, the colour or the decimals of one tile. The panel itself draws the preview, and the tile changes only after you agree (app 1.2.2).
- **Rooms and names.** Puts devices into rooms and replaces unclear names; your automations keep working.
- **Dashboards by room.** Sketches drawn from the devices you have; nothing is created until you pick one.
- **Panel settings.** Brightness, screensaver, volume, colours, simple mode for grandparents; you see a preview first.
- **Panel on a cable.** Connect the panel to the computer with a USB-C cable. It installs Google's ADB tools if they are missing, reads Wi-Fi, temperature, memory and errors, copies pictures, types a Wi-Fi password for you and restarts the panel. Every step is asked separately on one request page, and you enter the PIN on the panel itself. It never writes firmware and never installs or removes apps.
- **Shown where you like.** Sketches open beside the chat, in the assistant's browser, or in the browser you always use.
- **Questions and reports.** Answers from the Lumio guides. For a hard problem it packs a report with private details masked, for you to read and send yourself.

Good to know:

- The computer has to be on your home network, with Python 3.9 or newer. An assistant that runs in the cloud cannot reach your home.
- You type your password on Home Assistant's own page. The access is kept in a file on your computer and ends after 7 days; say "revoke access to Home Assistant" to end it at once.
- Names of devices and the problems it reads pass through the AI service you use; so do sketches you choose to see beside the chat. It sends nothing to Lumio.
- Once a day it looks in this repository for a newer version and asks whether to update. Say "stop asking about updates" to turn that off.
- Tried with Claude on Home Assistant 2026.12.4 and a sample home. OpenCode, Gemini CLI and Copilot CLI were tried only as far as finding the skill. Not yet tried with Codex, Antigravity, Cursor or VS Code, on macOS, or with Home Assistant OS; on Windows only the cable part was tried. The cable part has read the state and taken a picture of the screen on a real P1 (4G) Ver 1 with firmware 1.2.1. Copying pictures, typing and restarting were tried in an emulator only. Entering the PIN on the panel and a real V1s are not tried yet.

## Troubleshooting

- **The panel is missing.** Check that Home Assistant and the panel can reach each other and that the network passes mDNS multicast. Check the firewall when using the simulator. If a WSS panel still does not appear, use [manual setup in Home Assistant](https://my.home-assistant.io/redirect/config_flow_start/?domain=lumio_panel) or **Settings → Devices & services → Add integration → Lumio Panel**. Enter the panel address and port (default **8766**), then enter the pairing code.
- **Repairs says that Home Assistant has security holes.** Make a backup, then open **Settings → System → Updates** and update Home Assistant to 2026.12.2 or later. The reminder goes away after the update.
- **The code is rejected.** Reopen **Settings › Connections › Pair with Home Assistant** on the panel to get a fresh code. If Home Assistant requests reauthentication, confirm you have the intended panel before pairing it again.
- **A panel update fails.** Check that the panel is online, can reach Home Assistant, and has a release available on the configured firmware channel. For the private source, verify the token's repository access and permissions in GitHub.

## Privacy and feedback

**Sharing is your choice.** The panel asks during setup, and nothing is collected until you agree there. From Lumio Panel 1.2.1 on, *Send periodic usage stats* tells Lumio how panels are used, so that the right things get better:

| Sent, as daily counts | Never sent |
|---|---|
| Kinds of pages and Settings pages opened | Device names, room names, entity IDs |
| Kinds of cards tapped: lights, covers, climate… | The time of any single tap or switch |
| Features used or left unfinished, options that are on | What you say to the assistant, pictures, sound |
| Errors, versions, temperature, Wi-Fi signal band | Network addresses, Wi-Fi name, serial number, location |

The counts go from your Home Assistant to the Lumio server once a day. The server keeps the figures of each panel for 30 days; after that only totals of all homes remain. The author and Claude, an AI assistant, read them. Panels that agreed before are asked again, because the policy has changed.

Home Assistant shows two switches per panel that can turn each choice off: *Send periodic usage stats* and, on newer panels, *Send each crash report*. When a panel crashes, fails an update or stays offline for 30 minutes, a repair offers to send a problem report; the page of each panel has a Feedback section, and there are the actions `send_feedback` and `delete_analytics_data`. No secret is stored in this integration: feedback you send goes to the Lumio server and is kept for 90 days in a private repository. Read the [privacy policy](docs/PRIVACY.md).

## Security and license

Report security issues privately through **Report a vulnerability** in the repository's Security tab. If the option is unavailable, request a private contact channel through the project maintainer without posting vulnerability details or credentials in public issues. [GitHub Security](https://github.com/Felix-Nguyen05/lumio-ha/security) · [Maintainer](https://github.com/Felix-Nguyen05)

Licensed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE).

## Author

Lumio Panel is created and maintained by **Felix Nguyễn (Nguyễn Tiến Thành)** · [felixnguyen.tech](https://felixnguyen.tech/en/about/) · [@Felix-Nguyen05](https://github.com/Felix-Nguyen05). © 2026 Felix Nguyễn.

Copies and forks must keep the [LICENSE](LICENSE) and [NOTICE](NOTICE) files and this attribution (Apache-2.0, section 4). The panel app, Lumio Core and the Lumio ROM are proprietary and are not covered by this license. Home Assistant shows the author on the device page (manufacturer and **Visit** link), in **Settings › System › Repairs › System information** and in diagnostics.
