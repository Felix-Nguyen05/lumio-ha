# Lumio Panel for Home Assistant

[Tiếng Việt](README.vi.md) · [Changelog](CHANGELOG.md) · [Reference: devices, functions, parameters, examples, limitations, troubleshooting](docs/reference.md)

Lumio Panel connects your panel to Home Assistant over your local network. Each panel appears as a device with controls for the screen and backlight, notifications, motion readings, and panel updates.

| Room card on the Lumio dashboard | Screensaver section of the panel card |
| --- | --- |
| ![Lumio room card with lights, curtain, air conditioner and weather tiles](docs/img/room-card.png) | ![Screensaver presets with a live preview](docs/img/screensaver-presets.png)<br>![Media browser for screensaver photos](docs/img/screensaver-media.png) |

Screenshots use sample data.

## Requirements

### Required

| You need | Where to set it up | Without it |
|---|---|---|
| Home Assistant Core **2026.11.0 or later** and an administrator account | — | The integration cannot be installed. |
| A Lumio Panel or the [Lumio Panel simulator](simulator/README.md) on the same local network as Home Assistant | [Pair a panel](#pair-a-panel) | Nothing to pair; the Lumio dashboard reports that no panel is connected. |
| Areas, with your devices assigned to them | **Settings → Areas** | The room card says "No areas configured"; devices without an area do not appear on it. |

**No third-party cards or add-ons are required** (no button-card, Mushroom, card-mod, layout-card…). The cards, dashboard strategy, theme and blueprints all ship inside Lumio Panel. `http`, `lovelace` and `media_source` are Home Assistant components and load automatically.

### Optional: install only what you want to use

Lumio Panel works without any of these; you only lose the feature named in the right-hand column.

| Feature | Install or set up | Without it you lose |
|---|---|---|
| New-release notice, one-tap update, **automatic update** blueprint | Install Lumio Panel from the **Marketplace** (not from a ZIP file) | No `update.lumio_panel` entity: Home Assistant shows no update notice and the automatic update blueprint cannot be used; update by hand from a ZIP. |
| Voice assistant on the panel | The **Google Generative AI** (Gemini) integration and a Google AI Studio API key; Lumio creates the assistant and Assist pipeline itself. If the key already has a Gemini entry of yours, Lumio only uses the agent there and never changes that entry | The panel reports that voice is not set up. Everything else works. |
| Fast spoken replies (0.2–0.8 s per sentence) | The **Google Translate text-to-speech** integration | Falls back to the Gemini voice, which is slower (about 3.5–4.6 s per sentence). |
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

Once a release is public, use the My Home Assistant button to open Lumio Panel in Marketplace. If you need to add the repository manually, use [Add from link](#install-before-catalog-approval). To try a local build, use the [ZIP instructions](#install-from-a-zip).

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

This method is available after the repository and a release are public.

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
python -I scripts/check_version.py v0.8.1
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

- **Home**: what needs a look, your scenes, the rooms and what is on.
- **Rooms**: the devices of each room.
- **Lumio panels**: all panels in one place. See which one needs an update or is offline, set all of them at once, give them one theme and sound set, message them, copy the look of one to the others, and open the settings of one.
- **Devices**: choose which cards a panel shows. Administrators only.

**What comes to Home by itself.** By default only devices with a room in Home Assistant come to the Home page of the panel and of the dashboard; smoke, gas, water leaks and alarms always do. To let every device in, turn on **Allow all** on the Lumio panels page. A Home page you have arranged stays as it is.

**Lumio theme.** Lumio writes one file of its own, `/config/themes/lumio_panel.yaml`, updates it with new releases and deletes it when you remove the last panel. It never edits your other theme files, and writes nothing if you already have a theme named `Lumio`. Home Assistant reads that folder only if `configuration.yaml` contains the lines below; the default configuration has them. Without them the Lumio dashboard uses the same colours built into its cards. Add them and restart if you want **Lumio** in Home Assistant's theme list, or if you edited the Lumio dashboard yourself (Take control). With `!include_dir_named` instead, Home Assistant cannot read this kind of file, so Lumio leaves it out. If you change that line to `!include_dir_named` later, delete `themes/lumio_panel.yaml` first; otherwise Home Assistant refuses to restart.

```yaml
frontend:
  themes: !include_dir_merge_named themes
```

**Upgrading from 0.5.16 or earlier.** The dashboard an earlier release created at `/lumio` and its **Lumio** sidebar entry stay as they are and keep working. The **Lumio dashboard** option is gone: edit or delete that dashboard in **Settings → Dashboards**, and hide the entry by editing your Home Assistant sidebar. After deleting the dashboard, restart Home Assistant and the entry goes too.

## Entities

| Entity | What it does |
| --- | --- |
| Light | Turns the backlight on or off and adjusts brightness. |
| Sensors | Screen state and last boot. The Wi-Fi signal diagnostic is disabled by default. |
| Binary sensor | Panel motion detection. |
| Buttons | Wake the screen, restart the app, and reboot the panel. |
| Notify | Sends a message and optional title to the panel. |
| Updates | Firmware update entities for the Lumio app and the ROM. The Lumio Core entity only shows the installed version: Core is updated together with the ROM. |
| Selects | Panel theme, layout and screensaver theme. Panels with a customizable screensaver add its preset and background. |
| Switches and numbers | Screensaver, sound effects, idle delay, volume and the screensaver photo interval. |
| Camera | Panel camera snapshots, with a camera switch, mode select and frame-rate number. |
| Media player | Panel speaker for TTS and audio. |
| Event | Panel touch: card tapped, scene activated, unlock held or page changed (panels that report touches). |
| Diagnostics | Wi-Fi network, Settings visibility, PIN status and kiosk lock state. |

Settings and diagnostics depend on what the panel firmware supports. Labels follow the Home Assistant language settings. Entities become unavailable if the panel disconnects and recover when it reconnects.

## Screensaver

On panels that support it, the panel card's **Screensaver** section edits the screensaver: five presets with a live preview, an animated scene picked from a grid of previews, five clock styles on panels that support them, colour or photos (upload or pick from Media, up to 24), the blocks shown and where, and the day and night look. Details: [reference](docs/reference.md#screensaver).

## Theme colour

Panels with a Lumio app that supports it add **Theme · Colour** (16 colours), **Hue shift** and **Lightness** (−100 to 100). Picking a colour resets both numbers. The panel keeps the colour readable, so a number may settle near the value you set. The Lumio room card follows the panel's colour; older panels keep amber.

## The page of one panel

**Visit** on the device page, or the panel in the **Lumio** dashboard, opens a page of its own: a picture of the panel that follows every change, the six groups of Settings on the panel, and the home screen, theme, wallpaper and screensaver chosen by picture. A search box finds a setting. People who are not administrators see only what they can change.

## Panel actions

Use the **Lumio** dashboard or Home Assistant actions to read a message aloud (`lumio_panel.speak`), show or hide panel Settings (`lumio_panel.set_settings_visible`), lock or temporarily unlock kiosk mode (`lumio_panel.set_kiosk`), or require a new PIN at the next Settings visit (`lumio_panel.reset_pin`). Settings visibility, kiosk and PIN controls require an administrator.

To set a PIN or change Wi-Fi, an administrator opens **Configure** for the panel and selects the corresponding form. Keep someone at the panel to confirm Wi-Fi changes within 30 seconds. If the panel cannot reconnect to Lumio Link within 90 seconds after switching, it restores the previous network.

## Updates

- **Home Assistant integration** — Installed from the Marketplace, Lumio Panel has an update entity (usually `update.lumio_panel`): when a new release is out, Home Assistant shows it in **Settings → Updates** with a badge in the sidebar. Install it there, then restart Home Assistant when prompted. To install new releases automatically, create an automation from the blueprint **Lumio · Auto-update the integration** (`auto_update.yaml`): pick the update entity, the time (default 03:00) and whether to restart Home Assistant and send a notification. It is off until you create it; a failed install is reported with a short reason and never restarts Home Assistant. It skips the run while Home Assistant creates, receives or restores a backup (Backup integration's **Backup Manager state** sensor, found even if renamed; without the Backup integration, which Home Assistant sets up by default, this check cannot block) or installs another update. A manual ZIP install has no update entity, so it is neither announced nor updated automatically: replace the integration files with the new release ZIP contents and restart Home Assistant, or switch to the Marketplace install.
- **Lumio panel updates** — From ROM 1.0.0 on, a panel takes a new ROM over the network, V1s and P1 (4G) alike, and keeps the data on it. When a new release is out, the **ROM** update entity of the panel shows it in **Settings → Updates**; install it from there, or update on the panel itself from its Updates page. The [roadmap](docs/roadmap.md) says which models were tested on a real device. The panel restarts by itself while it installs, so keep it powered. The Lumio app and Lumio Core come with the ROM; updating the app alone over the network on the Stable channel is not open yet. The panel checks the manifest signature, package SHA-256 and signing certificate before installing. Home Assistant looks for a new release when it starts and every 6 hours, downloads the ROM (about 300 to 700 MB) only when a panel needs it, keeps it out of your backups, and shows a repair if the disk is too full. A panel with a ROM older than 1.0.0 is installed by cable with LumioFlasher.

In the Lumio Panel entry's **Configure** options, **stable** is for normal use. The **beta** channel is for test devices. Panels that support it follow this choice, and the channel can then no longer be changed on the panel. With the **GitHub token** field empty, the integration uses the public [firmware mirror](https://github.com/Felix-Nguyen05/lumio-releases). If you have access to the private firmware repository, enter a fine-grained GitHub token limited to `Felix-Nguyen05/lumio-panel` with only **Contents: Read** under repository permissions. Save with the field empty to switch back to the mirror.

## Roadmap

Current version: **0.8.1** · [release notes](https://github.com/Felix-Nguyen05/lumio-ha/releases) · [full roadmap](docs/roadmap.md)

| 🔨 Now | ⏭️ Next | 💡 Later |
|---|---|---|
| Default Marketplace (HACS) catalog listing | Previews read the panel's own sensors | Doorbell and gate pop-up |
| Smoke, gas and water leak alerts that repeat until somebody answers | Timers by voice | Time-of-day backgrounds |
| | | Album management, QR pairing |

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

## Troubleshooting

- **The panel is missing.** Check that Home Assistant and the panel can reach each other and that the network passes mDNS multicast. Check the firewall when using the simulator. If a WSS panel still does not appear, use [manual setup in Home Assistant](https://my.home-assistant.io/redirect/config_flow_start/?domain=lumio_panel) or **Settings → Devices & services → Add integration → Lumio Panel**. Enter the panel address and port (default **8766**), then enter the pairing code.
- **The code is rejected.** Reopen **Settings › Connections › Pair with Home Assistant** on the panel to get a fresh code. If Home Assistant requests reauthentication, confirm you have the intended panel before pairing it again.
- **A panel update fails.** Check that the panel is online, can reach Home Assistant, and has a release available on the configured firmware channel. For the private source, verify the token's repository access and permissions in GitHub.

## Privacy and feedback

Panels with Lumio app support ask during setup whether to share anonymous analytics; nothing is collected until you agree there. Home Assistant shows two switches per panel that can turn each choice off: *Send periodic usage stats* and, on newer panels, *Send each crash report*. When a panel crashes, fails an update or stays offline for 30 minutes, a repair offers to send a problem report; the Lumio dashboard has a Feedback tab and the `send_feedback` and `delete_analytics_data` actions. No secret is stored in this integration: reports go to the author's relay, which writes them to a private repository. Read the [privacy policy](docs/PRIVACY.md).

## Security and license

Report security issues privately through **Report a vulnerability** in the repository's Security tab. If the option is unavailable, request a private contact channel through the project maintainer without posting vulnerability details or credentials in public issues. [GitHub Security](https://github.com/Felix-Nguyen05/lumio-ha/security) · [Maintainer](https://github.com/Felix-Nguyen05)

Licensed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE).

## Author

Lumio Panel is created and maintained by **Felix Nguyễn (Nguyễn Tiến Thành)** · [felixnguyen.tech](https://felixnguyen.tech/en/about/) · [@Felix-Nguyen05](https://github.com/Felix-Nguyen05). © 2026 Felix Nguyễn.

Copies and forks must keep the [LICENSE](LICENSE) and [NOTICE](NOTICE) files and this attribution (Apache-2.0, section 4). The panel app, Lumio Core and the Lumio ROM are proprietary and are not covered by this license. Home Assistant shows the author on the device page (manufacturer and **Visit** link), in **Settings › System › Repairs › System information** and in diagnostics.
