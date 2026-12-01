# Lumio privacy policy

`policy_version: 1` · effective 2026-12-01 · [Tiếng Việt](PRIVACY.vi.md)

Lumio is a Home Assistant panel by Felix Nguyễn (Nguyễn Tiến Thành). This policy covers two things: **anonymous analytics** (only if you agree) and **feedback** (only when you press Send).

## Your choice
- The panel asks once during setup: **Agree** or **Do not agree**. Nothing is preselected and nothing is collected until you choose.
- You can turn sharing off at any time in the panel's Settings › Privacy or with the Home Assistant switch *Share anonymous analytics*. Home Assistant can turn it off, but it can only turn it back on for the same policy version you already accepted on the panel.
- If this policy changes, its version goes up and the panel asks again. Home Assistant stops sending until you agree to the new version.
- Feedback is separate: each press of Send is one consent, even with analytics off. Without analytics, only what you wrote and the version numbers are sent.

## What is collected (only with consent)
- A random install ID for your Home Assistant and a panel ID derived from it. Neither reveals a serial number or MAC address.
- Versions: app, core, ROM, board (J2/J3), Home Assistant, integration, language.
- Daily totals: uptime, screen-on minutes, restarts, Link reconnects and offline minutes, Wi-Fi signal band, free memory, peak temperature, overheat count.
- Daily usage counts: which page types were opened (home, room, scenes…), card taps per device **type** (light, switch…), scene runs, voice sessions and error codes, minutes of camera and screensaver, settings opens.
- Errors: app crash type and the Lumio/Android/Java stack frames (never the error message), "not responding" counts, update result codes.
- Logs, only when you tick "Attach logs" on a feedback: recent warnings from Lumio and from the Lumio Home Assistant integration.

## What is never collected
Pictures, camera frames, video, sound or recordings, voice text, notification text, screenshots; IP, MAC, Wi-Fi names, your Home Assistant address, tokens, PINs, passwords, keys, serial numbers, IMEI, Android ID; device names, entity IDs, area or room names, people's names; location, time zone, calendars, contacts; your layouts and templates; logs of other apps or the system.

Before anything is stored or sent, the panel and Home Assistant both remove IP and MAC addresses, emails, phone numbers, URLs, tokens, Wi-Fi names, file paths and entity IDs from free text and logs, and drop any field not on the list above.

## Why
To find and fix bugs and to decide what to improve. Not for advertising, not sold, not shared.

## Where it goes and how long
1. The panel keeps at most 256 KB for up to 7 days.
2. Your Home Assistant keeps at most 5 MB for up to 30 days (`.storage/lumio_panel.analytics`, `/config/lumio_panel/feedback/`).
3. Once a day, Home Assistant sends the totals to the author's relay (a Cloudflare Worker), which stores them in a **private** GitHub repository only the author can read. Raw daily totals are deleted after **30 days**; problem reports and feedback after **90 days**.

If the relay cannot be reached, reports wait in the outbox. You can download them from the Lumio dashboard (Feedback › Download unsent reports) and send them yourself.

## Delete your data
- Turning sharing off deletes the panel's buffer and that panel's data in Home Assistant.
- The action `lumio_panel.delete_analytics_data` (or "Delete collected data" on the panel) deletes local data. Without a panel chosen it also asks the relay to delete everything for your install and starts a new anonymous ID.

## Legal basis
Your free, specific, informed and withdrawable consent (Vietnam Decree 13/2023/NĐ-CP on personal data protection; compatible with GDPR article 7).

## Contact
Felix Nguyễn · https://felixnguyen.tech · GitHub [@Felix-Nguyen05](https://github.com/Felix-Nguyen05)
