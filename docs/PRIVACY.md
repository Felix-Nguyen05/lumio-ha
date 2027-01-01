# Lumio privacy policy

`policy_version: 1` · effective 2026-12-01 · [Tiếng Việt](PRIVACY.vi.md)

Lumio is a Home Assistant panel by Felix Nguyễn (Nguyễn Tiến Thành). This policy covers three things: **anonymous analytics** (only if you agree), **feedback** (only when you press Send) and **registering your panel with Lumio** (only if you turn it on, from Lumio 1.0.0).

## Your choice
- The panel asks once during setup: **Agree** or **Do not agree**. Nothing is preselected and nothing is collected until you choose.
- You can turn sharing off at any time in the panel's Settings › System › PIN and privacy (Lumio 1.1.1 or earlier: Settings › Device info) or with the Home Assistant switch *Send periodic usage stats*. Home Assistant can turn it off, but it can only turn it back on for the same policy version you already accepted on the panel.
- If the analytics part changes, its version goes up and the panel asks again. Home Assistant stops sending until you agree to the new version.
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
- Calls between panels are off by default. The microphone opens only when somebody at that panel calls or taps **Answer**. What it hears goes to your Home Assistant, which passes it to the other panel and neither stores nor logs it. If the wake word is on, Home Assistant also waits for it during the call, and the few seconds after it go to speech to text.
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

## Registering your panel with Lumio

“Register this panel with Lumio” is available from Lumio 1.0.0. It is a separate choice and is **off by default**. Saying yes or no to analytics does not answer it. While it is off, the panel sends nothing to Lumio through this setting, and it still works and updates as usual.

When it is on, unlike analytics, the data sent **identifies your panel**. It is used to support and repair panels, to decide when updates go out, and to lock panels; it is never used for advertising and never sold. The sections Why, Where it goes and Delete your data in this file cover analytics and feedback only.

- **When registering, and when it has to register again:** serial number and Wi-Fi MAC address, hardware version, software versions, the time you agreed, and the panel’s public identity key.
- **About every 5 minutes (panels before version 1.2.0: about every hour, and every 5 minutes for an hour after a command):** software versions, update channel, language, whether it is plugged in or on battery, free storage in five levels, release group number, update state and error code, whether the panel is locked from afar and until when, results of commands, and the panel’s ID, a sequence number and a signature.
- **When Lumio collects a log to fix a problem:** up to 5,000 recent log lines from Lumio Core. Before sending, the panel looks for and hides tokens, web addresses, emails, Wi-Fi names, MAC and IP addresses, phone numbers, serial numbers and Home Assistant entity IDs. The panel sends the log when Lumio requests it, without asking you each time.
- **When you join the Beta program** (from Lumio 1.2.1, a separate choice, **off by default**; joining also turns registration on): about every 6 hours, sooner after an error, at most 5 MB a day, the panel sends its whole system log from the moment you join, of every app on the panel, with the versions it runs, memory, temperature, power and update results. Before that it hides passwords, access tokens, PINs, Wi-Fi names, network and web addresses, emails, phone numbers, serial numbers, MAC addresses and Home Assistant entity IDs; this is automatic, so a few details may slip through, for example the name of a device. Lumio and Claude, an AI assistant by Anthropic, read the logs to fix bugs. They are kept on the Lumio server and in a private GitHub repository for 30 days; after that only the count of each bug remains, without any panel code. You can leave at any time: the panel stops sending at once, and Lumio deletes its Beta logs within 24 hours of receiving the request. GitHub itself may keep old copies inside that private repository for some time, which Lumio cannot set.
- **Never sent:** camera pictures, sound, location, Wi-Fi name, the devices and rooms in your home, or your Home Assistant address or password. Beta logs never have pictures, sound or location either; the rest is hidden automatically, as above.
- **Through your Home Assistant:** the panel sends directly to the Lumio server. If the direct connection fails three times in a row, it sends this report through your own Home Assistant, with fewer items. When there is no direct connection, the requests to register and to delete also go this way, in an encrypted package that Home Assistant cannot read; this needs the Lumio integration 0.5.20 or later. Logs never go this way. Home Assistant only passes it on; it keeps nothing and adds nothing about your home. Lumio can tell which way a report came. If the panel connects to Home Assistant over `http://`, this report is not encrypted inside your home network.
- **What Lumio can do from afar:** restart the Lumio app and clear its cache, tell the panel to look for an update, reset the update channel, hold back an update for up to 14 days, collect a log, lock the screen, unlock it or view the unlock code (including for a lock you set), and end the panel’s registration.
- **Turning it off and deleting:** on the panel, open Settings, Panel and updates, Device info, Register this panel with Lumio, then turn the switch off; or, if you have an account, delete the panel on the My panels page. Once Lumio receives the request, the panel’s serial number, MAC address, logs, commands and history are deleted within 24 hours, and from backups within 30 days. Lumio still keeps a record of actions and an identifier of the panel, for up to 24 months. While the panel is locked, you cannot turn this off or delete the panel.

**Full policy:** [Privacy when you register a panel with Lumio](https://lumio.felixnguyen.tech/en/privacy/), including when Lumio locks a screen, the order to stop working with no end date (it cannot be sent at present), how long data is kept, what Cloudflare sees, and your account. Where the two differ, that page is correct.

## Delete your data
- Turning sharing off deletes the panel's buffer and that panel's data in Home Assistant.
- The action `lumio_panel.delete_analytics_data` (or "Delete collected data" on the panel) deletes local data. Without a panel chosen it also asks the relay to delete everything for your install and starts a new anonymous ID.

## Legal basis
Your free, specific, informed and withdrawable consent (Vietnam Law on Personal Data Protection 91/2025/QH15, in force since 2026-01-01; compatible with GDPR article 7).

## Contact
Felix Nguyễn · https://felixnguyen.tech · GitHub [@Felix-Nguyen05](https://github.com/Felix-Nguyen05)
