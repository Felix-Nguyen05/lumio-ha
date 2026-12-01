# Lumio MQTT contract

[Tiếng Việt](mqtt.md) · [Lumio Link protocol](protocol.md)

MQTT is an optional bridge for Home Assistant (HA), Node-RED and other MQTT clients. Home Assistant discovers the panel through its built-in MQTT integration. Lumio Link remains the primary connection and handles pairing and updates.

## Topics and session

`<panel_id>` is the stable mDNS TXT `id` (lowercase ASCII matching `[a-z0-9]{8,32}`). `<discovery_prefix>` defaults to `homeassistant` and must match the prefix configured in HA. Changing it affects discovery topics only.

| Topic | Publisher | Payload | QoS | Retain |
| --- | --- | --- | --- | --- |
| `lumio/<panel_id>/availability` | Panel or broker (LWT) | UTF-8 `online` or `offline`, case-sensitive | 1 | Yes |
| `lumio/<panel_id>/state` | Panel | Full UTF-8 JSON snapshot | 1 | Yes |
| `lumio/<panel_id>/<entity>/set` | Controller | UTF-8 payload from the command table | 1 | No |
| `<discovery_prefix>/device/lumio_<panel_id>/config` | Panel | [Device discovery JSON](mqtt-examples/device-discovery.json) | 1 | Yes |

The panel uses MQTT 3.1.1 over TCP, with a Java 8 client targeting Android API 23. Use clean sessions, CONNECT username/password and a retained `offline` LWT, PUBLISH at QoS 0 or 1, SUBSCRIBE at QoS 1, PUBACK, PINGREQ/PINGRESP and DISCONNECT. QoS 2, MQTT 5 and WebSocket transport are outside the protocol.

On each connect, install the allowlisted command subscriptions and publish retained discovery and the current snapshot before retained `online`. Republish discovery when select options or device metadata change. Retained discovery and state also serve HA when HA restarts. Publish retained `offline` before a graceful shutdown, including when MQTT is disabled, and wait for its PUBACK before DISCONNECT. On timeout, close the transport so the broker can publish the will, as it does on unexpected loss. An empty retained payload on the discovery topic removes the registration when decommissioning it or changing the prefix on the same broker. A routine disconnect keeps the registration.

Use one background thread, a 60 s keepalive and exponential reconnect backoff from 2 s up to 5 min with jitter. Coalesce state changes to at most one snapshot per second. Keep at most 50 outstanding QoS 1 messages and send the latest snapshot after reconnection. Disabling MQTT stops reconnecting and closes the socket.

## State schema

The [example snapshot](mqtt-examples/state.json) is a flat object with all fields below. Each snapshot replaces the previous one. Consumers should disregard unknown keys and use `availability` to distinguish live data from retained data for an offline panel.

| Field | JSON type and values | Source and meaning |
| --- | --- | --- |
| `temperature_c` | Integer −50…200, or `null` | Highest reported whole °C value from thermal zones whose driver type contains `cpu` or `soc` (case-insensitive). `null` means no valid CPU/SoC reading. |
| `brightness` | Integer 0…255 | Panel brightness level, also used by the MQTT JSON light. |
| `motion` | Boolean | Panel motion detector. |
| `screen` | String `on`, `screensaver`, `off` | Current screen state. |
| `state` | String `ON`, `OFF` | MQTT JSON light power. `OFF` exactly when `screen` is `off`. |
| `theme`, `layout`, `screensaver_theme` | Strings | Current option IDs from the corresponding discovery `options`. |
| `volume` | Integer 0…100 | Volume percentage. |
| `idle_s` | Integer 15…3600 | Screensaver idle timeout in seconds. |
| `screensaver` | Boolean | Screensaver enabled setting. `screen` reports whether it is currently running. |

## Discovery and command allowlist

The discovery object groups all 14 entities into one HA device. Top-level `device` provides the stable identifier `lumio_<panel_id>`, display name and model metadata. `origin` identifies the software publishing discovery. The shared `availability` list maps the availability topic and its two payloads to all components. Each entry in `components` has an immutable key from the following table, a `platform`, a display `name` and a globally stable `unique_id` of `lumio_<panel_id>_<key>`. Changing a label, language, broker or discovery prefix preserves these identifiers. Select option IDs come from the panel's current `themes`, `layouts` and `screensaver_themes` lists.

| Key | HA platform | State / command payload on `<key>/set` |
| --- | --- | --- |
| `temperature` | `sensor` | `temperature_c` in °C, unknown when null. Read only. |
| `brightness` | `sensor` | `brightness` on the 0…255 scale. Read only. |
| `motion` | `binary_sensor` | `motion`, mapped to `ON`/`OFF`. Read only. |
| `screen` | `sensor` | `screen` enum. Read only. |
| `backlight` | `light` | JSON with required `state` (`ON` or `OFF`). For `ON`, optional integer `brightness` from 1 to 255. `ON` without brightness keeps the panel's configured level. `OFF` takes only `state`. Discovery must set both `flash` and `transition` to `false` so HA exposes only power and brightness controls. See [sample command](mqtt-examples/backlight-set.json). |
| `theme` | `select` | Exact option ID, such as `lumio_dark`. |
| `layout` | `select` | Exact option ID, such as `rooms`. |
| `screensaver_theme` | `select` | Exact option ID, such as `clock`. |
| `volume` | `number` | ASCII base-10 integer 0…100, without quotes. |
| `idle_s` | `number` | ASCII base-10 integer 15…3600, without quotes. |
| `wake` | `button` | `PRESS`, wakes the panel. |
| `restart_app` | `button` | `PRESS`, restarts the app. |
| `notify` | `notify` | Plain UTF-8 message, 1…500 Unicode code points, containing at least one non-whitespace character and no NUL. HA action `notify.send_message` passes the message body. The panel supplies the title. |
| `screensaver` | `switch` | `ON` enables the screensaver, `OFF` disables it. |

Subscribe to the ten command topics in the table by exact name. Ignore retained replays, unknown topics, malformed UTF-8/JSON, invalid values and unexpected JSON keys. Controllers must always publish commands with retain disabled. MQTT 3.1.1 clears the retain bit on live deliveries to existing subscribers, so the panel can only detect retained replays on subscription. Use the same panel controls as Lumio Link and publish the actual resulting snapshot for stateful commands. PUBACK acknowledges MQTT delivery. Read the resulting state to confirm changes. For one-shot commands (`wake`, `restart_app`, `notify`), suppress retransmissions of already processed deliveries identifiable within the session. QoS 1 can still deliver a command twice across sessions.

**Blocked over MQTT:** PIN set/reset, show/hide Settings, kiosk, Wi-Fi, `ha_credentials`, unpair, updates/OTA and Dev mode. These require paired Lumio Link. The MQTT allowlist also excludes device reboot and generic command forwarding.

### Home Assistant compatibility

The target is HA Core 2026.11. In an offline check on **Core 2026.9.4**, `DEVICE_DISCOVERY_SCHEMA` accepted the `device-discovery.json` example. After applying the shared fields, each platform schema preserved the `availability` topic, `device` identifier, `origin` name and `unique_id` for all 14 entities. Adding a `translation_key` to each configuration showed that all 14 entity schemas discarded it. Publish a plain `name` in the panel's configured language (Vietnamese or English), keep the wire values language-independent and let HA localize its built-in device classes. The JSON sample uses English names. Users may also rename entities in HA. [HA MQTT discovery documentation](https://www.home-assistant.io/integrations/mqtt/#mqtt-discovery) · [HA Core MQTT schema](https://github.com/home-assistant/core/blob/2026.9.4/homeassistant/components/mqtt/schemas.py) · [HA MQTT Notify](https://www.home-assistant.io/integrations/notify.mqtt/)

Verification against 2026.11 remains pending. If that target cannot consume device discovery, publish one retained payload per entity at `<discovery_prefix>/<platform>/lumio_<panel_id>/<key>/config`. Copy the component object without `platform`, which the topic supplies, and add the shared `device`, `origin`, `availability` and `qos`. Keep the same stable identifiers and publish only one discovery format per panel. Clear each old discovery topic when removing the fallback registration. [HA Core 2026.11 MQTT schema for release verification](https://github.com/home-assistant/core/blob/2026.11.0/homeassistant/components/mqtt/schemas.py)

## Panel configuration

**Settings → Connection → MQTT** is behind the PIN and hidden while HA locks Settings. MQTT defaults to off. The screen provides enable/disable, broker host and port, username, password, TLS, certificate pin, discovery prefix and **Test connection**. TLS uses the system `SSLSocket` (standard TLS port 8883) with certificate and hostname verification by default. A self-signed broker can use a pinned SHA-256 fingerprint of the leaf certificate in DER format. The configured pin must match and TLS failures must abort the connection.

Store the password encrypted as in `AuthStore` (AES-GCM with AndroidKeyStore). Exclude it from HA configuration backups. Keep passwords, tokens and user command payloads out of logs and secrets out of retained messages. Broker permissions should allow the panel to publish only its discovery and telemetry and receive only its command topics.

## Examples

The samples use panel ID `demo1234` and a local test broker. From `ha/docs`, publish the sample as a test panel.

```sh
mosquitto_pub -h 127.0.0.1 -V mqttv311 -q 1 -r -t homeassistant/device/lumio_demo1234/config -f mqtt-examples/device-discovery.json
mosquitto_pub -h 127.0.0.1 -V mqttv311 -q 1 -r -t lumio/demo1234/state -f mqtt-examples/state.json
mosquitto_pub -h 127.0.0.1 -V mqttv311 -q 1 -r -t lumio/demo1234/availability -m online
mosquitto_pub -h 127.0.0.1 -V mqttv311 -q 1 -t lumio/demo1234/backlight/set -f mqtt-examples/backlight-set.json
```

In Node-RED, connect an **MQTT in** node for `lumio/demo1234/state` to a **JSON** node (always convert to JavaScript object), then to **Debug** to inspect `msg.payload`. Subscribe to `lumio/demo1234/availability` separately for online status. To set volume, connect an **Inject** node with payload type **string** and value `40` to **MQTT out** on `lumio/demo1234/volume/set` with QoS 1 and retain disabled.

Testing on the real HA instance and installing Mosquitto and the MQTT integration there belong to the main session after user approval.
