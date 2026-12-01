# Lumio voice assistant: default setup (PLAN-038)

The default "brain" for the Gemini assistant (Google AI Studio key). Source: `custom_components/lumio_panel/voice_defaults.py` (`default_profile`, contract C-005).

## Defaults

- **Name:** `Lumio` (vi and en). The rules contain `{name}`, replaced by the guest-chosen name.
- **Rules (prompt):** only control shared devices; at most 2 sentences, no markdown; never invent states, ask when unsure; ask which room when ambiguous; confirm before unlocking or turning everything off; never reveal passwords, PINs or API keys.
- **Restore defaults:** `default_profile(lang)` returns the factory `{name, language, prompt}`; HA calls it via `lumio_panel.configure_voice` with `reset: true` or the `assistant_reset` options step.

## Entities shared with Assist

`suggested_exposed(hass)` suggests entities in: light, switch, fan, cover, climate, media_player, scene, script, sensor, binary_sensor, input_boolean, vacuum, humidifier, water_heater. Disabled, hidden, diagnostic and config entities are skipped.

Locks, alarms and cameras are **not** shared by default; the guest opts in under HA *Settings → Voice assistants → Expose*. YAML entities without a `unique_id` are not suggested.

## Sample phrases

| Phrase | Result |
|---|---|
| "Turn on the living room light" | Direct control |
| "What's the bedroom temperature?" | Reads a shared sensor |
| "Turn off all lights" | Confirms, then turns off |
| "Good morning" | Blueprint `voice_good_morning.yaml` activates the chosen scene |

## Blueprint `voice_good_morning.yaml`

A `conversation` trigger with optional phrases (`[word]` is optional) that turns on a `scene`/`script` and answers in one sentence. Sentence triggers run before Gemini is called, so they are fast and use no API calls.

## Continuous conversation (PLAN-039)

- The default rules tell the assistant to remember the device and room from earlier turns ("turn it off"), ask only when needed, and end questions with "?" so the panel keeps listening.
- Blueprint `voice_end_session.yaml`: when the user says "thank you", "stop", "that's all", "cảm ơn", "thôi"…, the assistant answers briefly ("Không có gì!") then calls `lumio_panel.end_voice_session` (C-006) so the panel ends the session without reopening the mic. Pick a panel in the blueprint or leave it empty for all panels. Handled locally, Gemini is not called.
- Phrase syntax: `(a|b)` picks one, `[word]` is optional. Each phrase needs at least one required word.
