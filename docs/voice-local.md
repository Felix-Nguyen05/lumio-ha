# Speech for Lumio: Google AI STT + local Piper TTS

Tiếng Việt: [voice-local.vi.md](voice-local.vi.md).

The Lumio voice pipeline uses **Google AI speech-to-text (STT)** and **Piper text-to-speech (TTS)** running on your own Home Assistant through Wyoming. Local STT with the Whisper add-on is possible only on a strong CPU.

| Part | Engine | Model or voice | Host |
| --- | --- | --- | --- |
| STT (recommended) | Google AI speech-to-text | — | any; needs Internet |
| STT (optional, local) | Whisper add-on (Wyoming, faster-whisper) | `small-int8`, `language: vi` | strong CPU only |
| TTS | Piper (Wyoming) | `vi_VN-vais1000-medium` | any |

Home Assistant shows a repair, **Set up speech for Lumio**, until a local (Wyoming) TTS engine and any STT engine exist. A cloud STT engine counts; the repair clears itself as soon as both are registered, with no restart or reload.

## Why not local STT by default

Measured on 01/12/2026 on a Home Assistant OS VM (qemux86-64):

| Whisper add-on model | Result |
| --- | --- |
| `vinai/PhoWhisper-small` (transformers) | add-on killed, out of memory |
| `vinai/PhoWhisper-base` (transformers) | hung for more than 120 s |
| `small-int8` (faster-whisper) | correct Vietnamese, 38 s |
| `base-int8` (faster-whisper) | wrong words, 22 s |

Use local STT only if your host reads a 2-second sentence in 5 seconds or less with `small-int8`.

## Steps

On Home Assistant OS the questions after pairing (**Quick setup and check** in the panel's options) do steps 1 and 2 for you and set up the wake word. By hand:

1. **Piper**: install the Piper add-on (or a `wyoming-piper` container), choose voice `vi_VN-vais1000-medium`, start it. Home Assistant discovers it through the Wyoming integration. Use wyoming-piper 2.0.0 or newer (or 1.6.0 started with `--streaming`): Piper then speaks the first sentence while the rest is still being written, so the panel answers sooner.
2. **STT**: set up Google AI speech-to-text. On a strong CPU you can instead set the Whisper add-on to:

   ```yaml
   model: small-int8
   language: vi
   ```

3. With the voice on **Automatic** (the default), Lumio picks Piper by itself when it has a voice for the assistant's language (`vi_VN-vais1000-medium` or `en_US-lessac-medium` when Piper offers them), and falls back to Google Translate, then Gemini, when it has none. When Piper becomes ready later, or is removed, Lumio changes the voice by itself; there is nothing to save again. A voice you picked yourself is kept.
4. Optional, faster speech-to-text: set up the **Google Cloud** integration with speech-to-text, choose the `latest_short` model in its options, then turn on **Google Cloud speech-to-text** on Lumio's assistant page, under **More settings**. The switch only appears once that integration is set up; it is off by default.

## Choosing a voice

Open the page of the panel (**Lumio** in the sidebar, or **Visit** on its device page) › **Sound** › **Voice and assistant**. The list has every voice your speech engines offer for the language of the assistant. **Listen** plays one sentence on the device in your hand and saves nothing; tap a voice to choose it.

| Engine | Voices | Speed |
| --- | --- | --- |
| Piper | Few in Vietnamese, more in English. Runs in your home | Fastest |
| Gemini | 30 voices that speak every language; Home Assistant 2026.11.3 and later add voices of native speakers (40 Vietnamese ones in 2026.12.4) | About 2.9 to 4.6 s for a short sentence: three voices, once each, on 2026.12.4 |
| Google Cloud | Those of the Google Cloud integration, if you set it up | Not measured |
| Google Translate | One | 0.2 to 0.8 s for each sentence |

A Piper voice that is used for the first time is downloaded first, so the first try can stay silent; press **Listen** again after a minute. When the engine of the chosen voice is removed, the assistant goes back to **Automatic**.

## Wake word

"Okay Nabu" is heard by **openWakeWord** on your Home Assistant, not on the panel. With the wake word on, the panel sends its microphone to Home Assistant while its screen is on and nothing plays; turn it off in the panel's options in Home Assistant, or on the panel in **Settings › Sound › Voice assistant**. Each panel that listens takes about a third of one CPU core of the server.

- **Home Assistant OS**: turn on **Answer when I say “Okay Nabu”** in **Quick setup and check**, and Lumio installs openWakeWord.
- **Home Assistant Container**: there is no app store. Run [wyoming-openwakeword](https://github.com/rhasspy/wyoming-openwakeword) as a container, then add **Wyoming Protocol** in **Settings › Devices & services** with its address and port (default `10400`). Lumio uses it as soon as it is there.

The wake word models that come with openWakeWord are licensed CC BY-NC-SA 4.0 (no commercial use). Lumio ships neither openWakeWord nor its models.

## Licenses


- **Piper** (`OHF-Voice/piper1-gpl`) is GPL-3.0. It runs as a separate Wyoming service; Lumio never bundles, links or ships Piper code. The older `rhasspy/piper` was MIT. Each voice has its own license in its `MODEL_CARD`; check `vi_VN-vais1000-medium` before commercial use.
- **Whisper add-on** (`wyoming-faster-whisper`) and the OpenAI Whisper models: MIT.
- **Google AI speech-to-text** sends audio to Google; see Google's terms.

Lumio itself only stores the names above as suggestions.
