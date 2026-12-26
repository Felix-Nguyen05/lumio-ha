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

1. **Piper**: install the Piper add-on (or a `wyoming-piper` container), choose voice `vi_VN-vais1000-medium`, start it. Home Assistant discovers it through the Wyoming integration. Use wyoming-piper 2.0.0 or newer (or 1.6.0 started with `--streaming`): Piper then speaks the first sentence while the rest is still being written, so the panel answers sooner.
2. **STT**: set up Google AI speech-to-text. On a strong CPU you can instead set the Whisper add-on to:

   ```yaml
   model: small-int8
   language: vi
   ```

3. With the **Fast** voice (the default), Lumio picks Piper by itself when it has a voice for the assistant's language, and falls back to Google Translate, then Gemini, when it has none. When Piper becomes ready later, or is removed, Lumio changes the voice by itself; there is nothing to save again. A voice you picked yourself in the Assist pipeline is kept.
4. Optional, faster speech-to-text: set up the **Google Cloud** integration with speech-to-text, choose the `latest_short` model in its options, then turn on **Google Cloud speech-to-text** in Lumio's advanced voice settings. The switch only appears once that integration is set up; it is off by default.

## Licenses


- **Piper** (`OHF-Voice/piper1-gpl`) is GPL-3.0. It runs as a separate Wyoming service; Lumio never bundles, links or ships Piper code. The older `rhasspy/piper` was MIT. Each voice has its own license in its `MODEL_CARD`; check `vi_VN-vais1000-medium` before commercial use.
- **Whisper add-on** (`wyoming-faster-whisper`) and the OpenAI Whisper models: MIT.
- **Google AI speech-to-text** sends audio to Google; see Google's terms.

Lumio itself only stores the names above as suggestions.
