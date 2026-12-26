# Lumio privacy policy

`policy_version: 1` · effective 2026-12-01 · [Tiếng Việt](PRIVACY.vi.md)

Lumio is a Home Assistant panel by Felix Nguyễn (Nguyễn Tiến Thành). This policy covers three things: **anonymous analytics** (only if you agree), **feedback** (only when you press Send) and **device registration** (only if you agree, asked separately; from Lumio 1.0.0).

## Your choice
- The panel asks once during setup: **Agree** or **Do not agree**. Nothing is preselected and nothing is collected until you choose.
- You can turn sharing off at any time in the panel's Settings › Privacy or with the Home Assistant switch *Send periodic usage stats*. Home Assistant can turn it off, but it can only turn it back on for the same policy version you already accepted on the panel.
- If this policy changes, its version goes up and the panel asks again. Home Assistant stops sending until you agree to the new version.
- Feedback is separate: each press of Send is one consent, even with analytics off. Without analytics, only what you wrote and the version numbers are sent.

## What is collected (only with consent)
- A random install ID for your Home Assistant and a panel ID derived from it. Neither reveals a serial number or MAC address.
- Versions: app, core, ROM, board (J2/J3), Home Assistant, integration, language.
- Daily totals: uptime, screen-on minutes, restarts, Link reconnects and offline minutes, Wi-Fi signal band, free memory, peak temperature, overheat count.
- Daily usage counts: which page types were opened (home, room, scenes…), card taps per device **type** (light, switch…), scene runs, voice sessions and error codes, minutes of camera and screensaver, settings opens.
- Errors: app crash type and the Lumio/Android/Java stack frames (never the error message), "not responding" counts, update result codes.
- Logs, only when you tick "Attach logs" on a feedback: recent warnings from Lumio and from the Lumio Home Assistant integration.

## What analytics and feedback never collect
Pictures, camera frames, video, sound or recordings, voice text, notification text, screenshots; IP, MAC, Wi-Fi names, your Home Assistant address, tokens, PINs, passwords, keys, serial numbers, IMEI, Android ID; device names, entity IDs, area or room names, people's names; location, time zone, calendars, contacts; your layouts and templates; logs of other apps or the system.

Before anything is stored or sent, the panel and Home Assistant both remove IP and MAC addresses, emails, phone numbers, URLs, tokens, Wi-Fi names, file paths and entity IDs from free text and logs, and drop any field not on the list above.

## Where your voice goes
The voice assistant works only after a Google AI Studio key is set up in Home Assistant. Nothing you say reaches Lumio's author; if you agreed to analytics, only the number of voice sessions and their error codes are counted.

| Step | Where it goes |
|---|---|
| You talk to the panel | The sound goes from the panel to your own Home Assistant. With an `http://` address it is not encrypted on your home network; with `https://` it is. |
| Speech to text | Google Gemini, or Google Cloud if you turned that option on. |
| The answer | Home Assistant first handles the commands it understands by itself. Everything else goes to Google Gemini as text, with the assistant's rules and the devices you shared with Assist (names, rooms, states). |
| Reading the answer | **Fast** voice: Piper in your Home Assistant when it has your language, otherwise Google Translate, otherwise Gemini. **Natural** voice: Gemini. |

If you choose other engines for the Lumio pipeline in Home Assistant, those engines get the sound or text instead.

- After an answer the microphone opens again for a few seconds (6 by default) so you can go on talking. Turn off **Keep listening after an answer** to stop that.
- The wake word is off by default. While it is on, the panel keeps sending the microphone's sound to your Home Assistant as long as the screen is on and nothing is playing. The wake word engine there waits for the phrase; only what follows goes on to speech to text.
- Each time Home Assistant starts, Lumio sends Gemini one short "OK" with the same rules and devices, so that your first question is not slow.
- Announcements sent to a panel may be read by Home Assistant's default speech engine, which can be a cloud one.
- What Google does with the data follows [Google's terms](https://aistudio.google.com/docs/terms), which differ between free and paid keys. To stop sending it, remove the Google Gemini entry in Home Assistant.

## Why
To find and fix bugs and to decide what to improve. Not for advertising, not sold, not shared.

## Where it goes and how long
1. The panel keeps at most 256 KB for up to 7 days.
2. Your Home Assistant keeps at most 5 MB for up to 30 days (`.storage/lumio_panel.analytics`, `/config/lumio_panel/feedback/`).
3. Once a day, Home Assistant sends the totals to the author's relay (a Cloudflare Worker), which stores them in a **private** GitHub repository only the author can read. Raw daily totals are deleted after **30 days**; problem reports and feedback after **90 days**.

If the relay cannot be reached, reports wait in the outbox. You can download them from the Lumio dashboard (Feedback › Download unsent reports) and send them yourself.

## Device registration (Lumio Fleet)
**Not in use yet (2026-12-22):** no panel sends this data, the server is not open to customers, and nothing has been sent. This section describes what will happen from Lumio 1.0.0, and only if you agree.

It is a separate question with its own switch. Saying yes or no to analytics does not answer it, and the panel works the same without it. Nothing is preselected. Unlike analytics, this data **identifies your device**.

- **Sent once when you agree:** the device's serial number and MAC address, board, versions, the time you agreed, and a public key made on the device.
- **Sent about once an hour after that:** versions, update channel, update state and error code, rollout group (a number from 0 to 99), language, mains or battery, free-storage level, lock state, and the results of commands. No serial number or MAC address.
- **Sent only when the author, or someone the author has authorised, asks for a log:** recent Lumio log lines, after removing addresses, emails, phone numbers, tokens, Wi-Fi names and entity IDs. The panel tells you when a log was taken.
- **Your internet address:** the server sees it, as every website does. It is used only to limit abuse and is not kept with your device.
- **Not sent:** your Home Assistant address or tokens, pictures, sound, voice text, or what you do on the panel.
- **What it is for:** finding your device when you ask for help, warranty, holding back a faulty update, and help from afar. The author and people the author has authorised can restart the Lumio app, clear its cache, look for updates, reset the update service, fetch a log, and lock or unlock the device. No other command exists.
- **Lock:** if a device is reported lost or stolen, the author, or someone the author has authorised, can lock it for at most 30 days at a time. That lock ends by itself, also without internet. A second kind, which does not end by itself, is built into the design but cannot be sent today; this policy will say when it may be used before that changes. While a device is locked, registration cannot be switched off.
- **Your account:** if you link the device to your account on the website, the server also keeps that link and the name you give the device.
- **Where and how long:** a server run by the author. Serial number and MAC address are encrypted; their last four characters stay readable so that a device can be found. Logs are deleted after 30 days, days-online after 180 days, the history of the device after 2 years, and a device that stays silent for 2 years is deleted.
- **Through Home Assistant:** if the panel cannot reach the server, your Home Assistant passes the signed request on to that one server. It does not read, store or log it, and adds only a note that it was passed on.
- **How to stop:** switch it off on the panel, or delete the device on the website. The device goes silent and its record, logs and history are deleted. If it is offline then, the deletion is sent when it is back online. For 2 years the server keeps only the device's key number and the date, so that an old consent cannot register it again, and the list of actions taken by the author and people the author has authorised.

## Delete your data
- Turning sharing off deletes the panel's buffer and that panel's data in Home Assistant.
- The action `lumio_panel.delete_analytics_data` (or "Delete collected data" on the panel) deletes local data. Without a panel chosen it also asks the relay to delete everything for your install and starts a new anonymous ID.

## Legal basis
Your free, specific, informed and withdrawable consent (Vietnam Law on Personal Data Protection 91/2025/QH15, in force since 2026-01-01; compatible with GDPR article 7).

## Contact
Felix Nguyễn · https://felixnguyen.tech · GitHub [@Felix-Nguyen05](https://github.com/Felix-Nguyen05)
