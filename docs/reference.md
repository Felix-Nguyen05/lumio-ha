# Lumio Panel reference

Vietnamese: [reference.vi.md](reference.vi.md). Installation and pairing steps are in the [README](../README.md).

## Supported devices

- Lumio panels: Sunmi V1s hardware (J2 and J3 boards) running the Lumio ROM with the Lumio app and Lumio Core. One config entry pairs one panel.
- The Lumio simulator in `simulator/` behaves like a panel for testing on a PC.
- Panels with an old Lumio app (Lumio Link v1 only) pair and report status, but have no controls. Home Assistant raises a repair until the app is updated.

Other Android tablets, phones or kiosk browsers are not supported.

## Supported functions

| Platform | Entities | Notes |
| --- | --- | --- |
| Light | Backlight | On, off, brightness. |
| Sensor | Screen, battery, Wi-Fi signal (disabled by default), Wi-Fi network, boot time, zone temperature, power source, supply voltage | Battery only on a real battery; power source and voltage when the panel reports them. |
| Binary sensor | Motion, overheated, Settings visible, Settings escape, PIN set, PIN reset pending, kiosk locked | Diagnostics are in the diagnostic category. |
| Button | Wake, restart app, reboot | |
| Notify | Panel notification | Title and message. |
| Media player | Panel speaker | TTS and audio URLs from Home Assistant media sources. |
| Camera | Panel camera | Snapshots over Lumio Link; switch, mode select and frame-rate number control it. |
| Select | Theme, screensaver theme, layout, layout style, density, default page, camera mode | |
| Switch | Screensaver, sound effects, camera, periodic usage stats, each crash report | |
| Number | Volume, screensaver delay, camera frame rate | |
| Update | Lumio app, Lumio Core, Lumio ROM | Stable or beta channel, public mirror or private repository. |
| Event | Panel touch | Card tapped, scene activated, unlock held, page changed. |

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
| Lumio dashboard | Show or recreate the `/lumio` dashboard. |
| Lumio voice assistant | Google API key, assistant name, rules, language (vi or en), fast or natural voice. |
| Advanced voice assistant | Natural voice name, offline voice pack, follow-up conversation and window, end-of-speech silence, maximum turns, session memory, chime, wake word. |
| Security · alarm | Stored alarm code for `alarm_disarm`, or clear it so the panel always asks. |
| Electricity cost (EVN) | Energy sensor (kWh), EVN residential tiers as `limit:price` pairs (VND/kWh before VAT), VAT %. Panels that support it get 24 h / 30 day use and this month's cost. |

For the voice pipeline (Google AI speech-to-text, local Piper `vi_VN-vais1000-medium`) see [voice-local.md](voice-local.md).

Polling intervals are not configurable.

## Data updates

- The panel pushes state over Lumio Link (WebSocket over TLS, `local_push`). Home Assistant pings every 15 seconds and reconnects after 1, 2, 5, 10, then every 15 seconds.
- Entities become unavailable when the connection drops and recover on reconnect. Home Assistant logs the loss and the recovery once each.
- Firmware releases are checked every six hours and when channel options change. Downloads are verified (signature and SHA-256) before a panel installs them.
- Anonymous daily totals, only when the panel owner agreed on the panel, are collected every hour.

## Use cases

- A wall panel per room with the `/lumio` dashboard, lights, scenes and cameras.
- Doorbell or alarm: show a camera on every panel and speak a warning (`show_camera`, blueprint "alarm triggered").
- Night mode: dim the backlight and switch the screensaver on at bedtime, wake the screen on motion.
- Voice assistant in Vietnamese or English with the wake word "Okay Lumio".
- Fleet upkeep: install app, Core and ROM updates from Home Assistant, back up and restore panel settings.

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

More examples and four bundled blueprints are in [automation.en.md](automation.en.md).

## Known limitations

- Local network only. Home Assistant and the panel must reach each other directly; there is no cloud relay.
- Discovery needs multicast DNS between the panel and Home Assistant. Some routers and VM bridges block it (for a Home Assistant VM on a macvtap bridge, enable `trustGuestRxFilters` on its network interface); see [troubleshooting.md](troubleshooting.md). You can always add a panel by address.
- The panel needs a local Home Assistant URL (Settings › System › Network) to call Home Assistant back.
- The camera is snapshot based; it is not a continuous RTSP stream.
- The voice assistant needs a Google API key for the cloud voices. Offline voice packs only read answers.
- Controls depend on the Lumio app version. Old apps show a repair and only basic entities.
- A reflashed panel has a new identity; pairing it again offers to replace the old entry so entity IDs stay.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Panel not discovered | Add it by address. Check multicast on the router or VM bridge ([troubleshooting.md](troubleshooting.md)). |
| "A different panel answers" repair | The router gave the panel a new address. Read it on the panel under Settings › About and use **Reconfigure**. |
| Pairing code rejected | Codes expire quickly. Open the pairing screen again on the panel and enter the new code. |
| Entities unavailable | The panel is off, asleep without Wi-Fi or on another network. They recover by themselves when it reconnects. A repair offers to send a report after 30 minutes. |
| "Panel app is too old" repair | Install the Lumio app update from the panel's update entity. |
| "GitHub rejected the token" repair | Create a new read-only token and enter it in **Configure › Firmware source**, or clear it to use the public mirror. |
| Update fails or rolls back | Check the update entity's last result; the panel keeps the previous version. Send a report from the repair or the Feedback tab. |
| Diagnostics | **Download diagnostics** on the device page. Credentials and personal data are removed. |

## Author

© 2026 Felix Nguyễn (Nguyễn Tiến Thành) · [felixnguyen.tech](https://felixnguyen.tech/en/about/). Apache-2.0, see [LICENSE](../LICENSE) and [NOTICE](../NOTICE).
