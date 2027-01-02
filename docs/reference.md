# Lumio Panel reference

Vietnamese: [reference.vi.md](reference.vi.md). Installation and pairing steps are in the [README](../README.md).

## Supported devices

- Lumio panels: Sunmi V1s (V1s Ver 1 and V1s Ver 2) and Sunmi P1 4G (P1 (4G) Ver 1 and P1 (4G) Ver 2) hardware running the Lumio ROM with the Lumio app and Lumio Core. One config entry pairs one panel.
- The Lumio simulator in `simulator/` behaves like a panel for testing on a PC.
- Panels with an old Lumio app (Lumio Link v1 only) pair and report status, but have no controls. Home Assistant raises a repair until the app is updated.

Other Android tablets, phones or kiosk browsers are not supported.

## Supported functions

Entity names start with the name of their group, so on the device page of Home Assistant the settings that belong together stand together. **Visit** on that page opens the Lumio page of the panel: the same settings in six groups, named as in Settings on the panel, chosen by picture.

| Group | Entities | Notes |
| --- | --- | --- |
| Everyday use | Screen brightness, Speaker, Wake screen, Message on the panel, Panel touch, Motion, Camera picture, Screen state, Timers, Assistant | The speaker plays TTS and audio from Home Assistant media sources. Panel touch reports a tapped card, an activated scene, an unlock held and a page change. Timers needs app 1.2.1 and Home Assistant 2026.12. Assistant is there on panels with the voice assistant and tells whether it is idle, listening, processing or responding. |
| Home screen | Layout, Simple mode, Microphone button, Motion icon, Allow editing on the panel, Layout style, Spacing, First page | Layout style is a diagnostic. The last two are disabled by default: the app stores them but draws nothing by them. |
| Theme, Wallpaper | Theme, Colour, Hue shift, Lightness; Wallpaper, Blur, Dim | |
| Screensaver | Screensaver, Scene, Preset, Background, Clock, Starts after, Photo interval | Preset, background and clock only on panels with a customizable screensaver ([Screensaver](#screensaver)). |
| Screen, Sound, Camera | Rotate 180°; Volume, Touch sounds; Camera, Mode, Frame rate, Brightness, Manual level (app 1.2.2) | |
| Update | App, Updater, System, Last check | Stable or beta channel, public mirror or private repository. |
| Admin | Maintenance mode, Show Settings on the panel, Restart app, Reboot panel, Take a picture of the screen, Revoke panel access; PIN set, PIN reset pending, App lock, Settings shown, Emergency gesture | The last five are diagnostics. |
| Privacy | Send usage stats, Send crash reports | |
| Network, Device | Wi-Fi, Wi-Fi signal (disabled by default); Temperature, five detailed temperatures, Power source, Supply voltage, Battery level, Battery status, Battery charging, Last boot, Self test, Picture of the screen | Which ones exist depends on what the panel reports. The temperature inside the case comes from the NTC sensor on the battery pads: with a battery fitted it is that of the battery, without a sensor it is missing. The three about the battery exist only while "Show the panel battery" is on at the panel (app 1.2.2). |

Besides those entities, the integration has:

- **Smoke, gas, carbon monoxide and water alerts** on every panel and phone, repeated until somebody presses I know: [README](../README.md#smoke-gas-and-water-alerts).
- **Every Luxpower inverter** that a panel reads is a device of its own, with sensors for the Energy dashboard (experimental): [README](../README.md#solar-inverter).
- **Every Tuya device** run inside the home network is a device of its own (experimental): [README](../README.md#tuya-devices-at-home-experimental).
- **A reminder in Repairs** while Home Assistant is older than 2026.12.2.

Panels paired with 0.6.0 or earlier keep their entity IDs, only the displayed names change. Names you gave yourself stay.

Actions, device triggers, conditions and device actions are listed in [automation.en.md](automation.en.md). Voice assistant settings are in [automation-voice.en.md](automation-voice.en.md).

## Installation parameters

| Field | Meaning |
| --- | --- |
| Panel | A panel found by zeroconf (`_lumio-panel._tcp`). Choose none to type the address. |
| Host | IP address or hostname of the panel, for example `192.0.2.57`. |
| Port | Lumio Link port, default `8766`. |
| Code | Six-digit pairing code or QR shown on the panel. It expires after a short time. |
| Key | Only for panels provisioned with a key in advance. Leave empty when using the code. |

**Reconfigure** changes host and port of the same panel. **Pair again** (re-authentication) asks for a new code when the panel no longer accepts the stored credentials.

## Configuration parameters

Open **Settings › Devices & services › Lumio Panel › Configure**.

| Step | Parameters |
| --- | --- |
| Firmware source | Release channel (stable or beta). Read-only GitHub token for the private repository; empty uses the public mirror. |
| Set panel PIN | Four to eight digits that unlock Settings on the panel. |
| Configure Wi-Fi | Network name, security (WPA, open, WEP), password, hidden network. The panel asks for confirmation and restores the old network if the new one fails. |
| Lumio voice assistant | Google API key, wake phrase (off by default, ready-made phrases of your engine), continuous conversation, voice of the assistant (automatic, or any voice of your speech engines), assistant name, language (vi or en). Under **More settings**: rules, offline voice pack, Google Cloud speech-to-text, end-of-speech silence, chime. The follow-up window, questions per conversation and conversation memory only show there once `lumio_panel.configure_voice` has changed them. The panel's own page in **Settings › Sound › Voice assistant** shows the same settings; change either one and the other follows. |
| Security · alarm | Stored alarm code for `alarm_disarm`, or clear it so the panel always asks. |
| Electricity cost (EVN) | Energy sensor (Wh, kWh or MWh), EVN residential tiers as `limit:price` pairs (VND/kWh before VAT), VAT %. Panels that support it get 24 h / 30 day use and this month's cost. |
| Energy sensors | Sensors for the energy tiles: follow the Energy dashboard, or choose your own for solar (up to 32 arrays), grid, home battery and home use. Power in W, kW or MW; energy in Wh, kWh or MWh. One setting for the whole house. If the home sends power to the grid but is not set to sell, today's home use in kWh is higher than it really is; Home Assistant shows a repair when that lasts 10 minutes. Shown for panels that support it. |
| Cameras on the panel | Cameras whose tiles only load a picture when tapped. Cameras with a battery sensor are picked already. Shown for panels that support it (Lumio Panel 1.0.0 or later). |
| Camera video | How many cameras Home Assistant converts to video for the panels at the same time, 0 to 8, for the whole house. Default 2; 0 means pictures only. Applies at once. Shown for panels that support it (Lumio Panel 1.0.0 or later). |

Opening locks, doors and gates by voice is off by default. An administrator turns it on for each panel under **Lumio** in the sidebar › **Voice**, and picks the devices.

For the voice pipeline (Google AI speech-to-text, local Piper `vi_VN-vais1000-medium`) see [voice-local.md](voice-local.md).

Polling intervals are not configurable.

## Screensaver

Panels with a customizable screensaver (Lumio app with the `saver_config` capability) get a **Screensaver** section in the Lumio card and three extra entities. The panel keeps the settings; Home Assistant reads them and sends changes with the revision it last saw. Older panels keep only the screensaver theme select.

![Screensaver section of the Lumio card](img/screensaver-presets.png)

| Tab | What you can change |
| --- | --- |
| Presets | Glass & metal (`scene`), Classic (`classic`), Photos (`photo`), Minimal (`minimal`), Dashboard (`dashboard`). Changing anything else turns the label into Custom (`custom`). Photos needs at least one photo. |
| Background | Animated scene, one photo, photo album or solid colour (drawn at most 20 % bright). Photo library of up to 24 photos: upload JPEG, PNG or WebP up to 15 MB and 40 megapixels, or pick from local Media. Home Assistant stores each photo as a JPEG of at most 600 KB fitted to 1280×720. Album interval 10 s to 1 h, shuffle, fit, overlay darkness 0–80 %. Scenes are picked from a poster grid; a scene the card has no picture for shows its name. |
| Blocks | Clock, date, lunar date, weather, air quality (AQI), indoor, activity, notices and up to 4 sensors, each on or off, in the main area, the side column or the bottom bar. Drag the handle, or use the arrow keys on it. Blocks in an area the layout does not draw are kept but hidden; the card warns about them. Panels with clock faces (0.5.0) also offer the clock style here: Digital, Analog, Solar arc, Lunar calendar or Bold. |
| Light & night | Daytime backlight 5–40 %. At night: amber clock only, or keep the layout and dim. Each preset has its own night default (Glass & metal and Minimal: clock; the others: dim). Night hours follow the panel's night setting. |

| Entity | Values |
| --- | --- |
| Select **Screensaver preset** (`screensaver_preset`) | `scene`, `classic`, `photo`, `minimal`, `dashboard`, `custom` (label only, cannot be selected). Its attributes carry the full configuration and revision. |
| Select **Screensaver background** (`screensaver_background`) | `scene`, `image`, `album`, `color` |
| Number **Photo change interval** (`screensaver_photo_interval`) | Album interval in seconds, 10–3600 |
| Select **Screensaver clock** (`screensaver_clock`) | `digital`, `analog`, `solar` (sun arc), `lunar` (moon phase and lunar date), `bold`. Only on panels that report clock styles (`saver_clock`); the list shows the styles the panel can draw. |

The screensaver theme select names the 13 ROM scenes (Glass bubble, Cosmos, Crystal, Dune, Geometric, Helix, Kinetic, Lantern, Liquid, Lotus, Silk, Terrazzo, Tourbillon); a scene this version does not know shows its id.

Actions (administrators), the device action **Set screensaver preset** and the blueprint `screensaver_context.yaml` are described in [automation.en.md](automation.en.md). If the panel changed its screensaver meanwhile, an action fails with `saver_stale` and the card offers **Reload**.

## Actions

All Lumio actions, as listed in **Developer tools → Actions**. Each takes the panel as `device_id` unless noted in its fields. Some actions need an administrator (for example Settings visibility, kiosk and PIN); Home Assistant refuses them for other users. Errors are translated; see [Troubleshooting](#troubleshooting). Field details and examples: [automation.en.md](automation.en.md).

| Action | Name | What it does |
| --- | --- | --- |
| `lumio_panel.install_rom` | Install ROM | Install the latest ROM on the selected panel. |
| `lumio_panel.set_layout` | Set panel layout | Apply changes to the panel layout at the observed revision. |
| `lumio_panel.set_screensaver` | Set screensaver | Change the screensaver of a panel. Send either a preset alone or the fields to change, with the current revision. |
| `lumio_panel.set_wallpaper` | Set home wallpaper | Change the wallpaper behind the home screen of the panel. Photos are always darkened at least 55% so the cards stay readable. |
| `lumio_panel.add_wallpaper_image` | Add wallpaper photo | Add a photo to the home wallpaper of the panel. Home Assistant resizes it to 1280×720 JPEG. |
| `lumio_panel.remove_wallpaper_image` | Remove wallpaper photo | Remove a photo Home Assistant stored for the home wallpaper of the panel. |
| `lumio_panel.add_screensaver_image` | Add screensaver photo | Add a photo from the media browser to the panel screensaver. Home Assistant resizes it to 1280×720 JPEG. |
| `lumio_panel.remove_screensaver_image` | Remove screensaver photo | Delete a photo that Home Assistant stored for the panel screensaver. |
| `lumio_panel.speak` | Speak | Read a message on the selected panel. |
| `lumio_panel.broadcast` | Tell everybody at home | Show a short message in large letters on the Lumio panels and read it aloud there. With no panel chosen it goes to every panel, and to voice assistants of other makers that can announce. The response names the panels that got it and those that missed it. |
| `lumio_panel.save_template` | Save ARGB template | Create or replace a shared lighting template. |
| `lumio_panel.delete_template` | Delete ARGB template | Remove a lighting template from all panels. |
| `lumio_panel.reorder_templates` | Reorder ARGB templates | Apply a complete ordering to the shared lighting templates. |
| `lumio_panel.set_edit_visible` | Allow layout editing | Show or hide the layout editing controls on the panel. |
| `lumio_panel.set_settings_visible` | Show or hide settings | Change settings navigation on the panel. |
| `lumio_panel.set_kiosk` | Set kiosk mode | Lock the panel or temporarily unlock it. |
| `lumio_panel.reset_pin` | Request PIN reset | Require a new PIN the next time settings open. |
| `lumio_panel.reboot` | Reboot panel | Restart the whole panel; it is back in about a minute. Refused in the first 5 minutes after a start, while an update is being installed and during an alarm. Needs app 1.2.2. |
| `lumio_panel.set_channel` | Set update channel | Set the update channel of the selected panel until it connects to Home Assistant again. To change it for good, choose the channel in **Configure › Firmware source**. The panel app must support this action. |
| `lumio_panel.send_notification` | Send notification to panel | Show a notification on the selected panel. |
| `lumio_panel.backup_config` | Back up panel settings | Save the panel settings to Home Assistant. |
| `lumio_panel.restore_config` | Restore panel settings | Restore the panel settings saved in Home Assistant. Turn on `previous` to use the backup before the latest one. |
| `lumio_panel.configure_voice` | Configure the voice assistant | Create or update the Lumio Gemini assistant and its Assist pipeline. With no fields it only returns the current status. |
| `lumio_panel.end_voice_session` | End voice session | Close the open voice session on one panel, or on every panel when no panel is chosen. The panel stops listening and forgets the conversation. |
| `lumio_panel.alarm_disarm` | Disarm alarm | Disarm an alarm with the code stored in Lumio security settings. The panel calls it only after its Lumio admin PIN is entered. |
| `lumio_panel.show_camera` | Show camera on panel | Turn on the panel screen and show the camera full screen. The panel must support show_camera. |
| `lumio_panel.send_feedback` | Send feedback | Send your feedback to the Lumio author. Only what you write, the app/HA versions and, if chosen, filtered logs are sent. If the Lumio server cannot be reached, the report waits in the outbox under `/config/lumio_panel/feedback/outbox` and can be downloaded from the Lumio dashboard. |
| `lumio_panel.delete_analytics_data` | Delete analytics data | Delete analytics collected for one panel, here and on the panel. With no panel chosen, delete everything for every panel, ask the Lumio server to delete this home's data and start a new anonymous ID. |
| `lumio_panel.set_simple_mode` | Set simple mode | Turn the panel's simple (guest) screen on or off and choose its 4–6 tiles. |
| `lumio_panel.set_maintenance` | Set maintenance mode | Lock the panel behind a page that says Under maintenance, with a reason and an expected end, or end that. Warnings and the doorbell still show; the Settings PIN of the panel ends it, too. |
| `lumio_panel.set_card_tap` | Choose what opens when touched | Choose which cards open their full screen page when touched, by kind or one by one. A card that does not open keeps its own buttons. |
| `lumio_panel.set_card_look` | Customize cards | Change single cards of a panel: their names and colors, which controls they have, and what they leave out. Only what is named here changes. A card that warns still shows everything. |
| `lumio_panel.copy_settings` | Copy settings to other panels | Copy the layout, theme colour, screensaver and wallpaper of one panel to up to 8 others. Only a preview unless `dry_run` is `false`. Returns what became of each part. |
| `lumio_panel.undo_copy` | Undo copied settings | Return one panel to its settings from before the last copy, within 7 days. |

## Data updates

- The panel pushes state over Lumio Link (WebSocket over TLS, `local_push`). Home Assistant pings every 15 seconds and reconnects after 1, 2, 5, 10, then every 15 seconds.
- Entities become unavailable when the connection drops and recover on reconnect. Home Assistant logs the loss and the recovery once each.
- Firmware releases are checked every six hours and when channel options change. Downloads are verified (signature and SHA-256) before a panel installs them.
- Anonymous daily totals, only when the panel owner agreed on the panel, are collected every hour.

## Use cases

- A wall panel per room with the Lumio dashboard, lights, scenes and cameras.
- Doorbell or alarm: show a camera on every panel and speak a warning (`show_camera`, blueprint "alarm triggered").
- Night mode: dim the backlight and switch the screensaver on at bedtime, wake the screen on motion.
- Voice assistant in Vietnamese or English: press the microphone button, or use a wake word engine of Home Assistant with one of its own phrases, such as "Okay Nabu". There is no Lumio wake phrase yet.
- Fleet upkeep: install app and ROM updates from Home Assistant, back up and restore panel settings.

## Examples

Wake the screen and announce when someone rings the doorbell:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.front_door_ding
    to: "on"
actions:
  - action: button.press
    target:
      entity_id: button.living_room_panel_wake
  - action: lumio_panel.show_camera
    data:
      device_id: 0123456789abcdef0123456789abcdef  # the panel's device ID
      entity_id: camera.front_door
  - action: tts.speak
    target:
      entity_id: tts.google_translate_vi_com
    data:
      media_player_entity_id: media_player.living_room_panel_speaker
      message: "Có người bấm chuông cửa"
```

Run a script when a card is tapped on the panel, using the event entity:

```yaml
triggers:
  - trigger: state
    entity_id: event.living_room_panel_panel_touch
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.event_type == 'card_tapped' }}"
actions:
  - action: script.movie_mode
```

Switch the screensaver to Minimal at bedtime (an administrator runs the automation):

```yaml
triggers:
  - trigger: time
    at: "22:30:00"
actions:
  - action: lumio_panel.set_screensaver
    data:
      device_id: 0123456789abcdef0123456789abcdef  # the panel's device ID
      config:
        preset: minimal
```

More examples and the bundled blueprints are in [automation.en.md](automation.en.md).

## Known limitations

- Local network only. Home Assistant and the panel must reach each other directly; there is no cloud relay.
- Discovery needs multicast DNS between the panel and Home Assistant. Some routers and VM bridges block it (for a Home Assistant VM on a macvtap bridge, enable `trustGuestRxFilters` on its network interface); see [troubleshooting.md](troubleshooting.md). You can always add a panel by address.
- The panel needs a local Home Assistant URL (Settings › System › Network) to call Home Assistant back.
- The camera is snapshot based; it is not a continuous RTSP stream.
- Photos imported on the panel itself have no preview in Home Assistant, and the card preview of the 3D scene is a still image.
- The voice assistant needs a Google API key for the cloud voices. Offline voice packs only read answers.
- Controls depend on the Lumio app version. Old apps show a repair and only basic entities.
- A reflashed panel has a new identity; pairing it again offers to replace the old entry so entity IDs stay.
- If you turn **Add to sidebar** back on for the dashboard that 0.5.16 or earlier created at `/lumio`, the sidebar shows **Lumio** twice; both open the same dashboard, so turn it off again or hide one of them in your sidebar.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Panel not discovered | Add it by address. Check multicast on the router or VM bridge ([troubleshooting.md](troubleshooting.md)). |
| "A different panel answers" repair | The router gave the panel a new address. Leave the panel on: Home Assistant normally finds it again within a few minutes. Still there after 10 minutes: read the address on the panel under Settings › Panel and updates › Device info and use **Reconfigure**. |
| Pairing code rejected | Codes expire quickly. Open the pairing screen again on the panel and enter the new code. |
| Entities unavailable | The panel is off, asleep without Wi-Fi or on another network. They recover by themselves when it reconnects. A repair offers to send a report after 30 minutes. |
| "Panel app is too old" repair | Install the Lumio app update from the panel's update entity. |
| "Still uses the … update channel" repair | Restart the panel; Home Assistant sets the channel again. The channel is chosen in **Configure › Firmware source**, not on the panel. |
| "GitHub rejected the token" repair | Create a new read-only token and enter it in **Configure › Firmware source**, or clear it to use the public mirror. |
| Update fails or rolls back | Check the update entity's last result; the panel keeps the previous version. Send a report from the repair or the Feedback tab. |
| Diagnostics | **Download diagnostics** on the device page. Credentials and personal data are removed. |

## Author

© 2026 Felix Nguyễn (Nguyễn Tiến Thành) · [felixnguyen.tech](https://felixnguyen.tech/en/about/). Apache-2.0, see [LICENSE](../LICENSE) and [NOTICE](../NOTICE).
