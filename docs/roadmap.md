# Lumio Panel roadmap

[Tiếng Việt](roadmap.vi.md) · [Changelog](../CHANGELOG.md) · [README](../README.md)

This page shows where the Lumio Panel integration for Home Assistant stands and what comes next. Each fix ships as its own version as soon as it passes its tests, so the board moves often. Items under **Next** and **Later** are plans: their order can change and they carry no dates.

Last updated: 2026-12-04 · current version: **0.5.5**

## Board

| ✅ Shipped | 🔨 In progress | ⏭️ Next | 💡 Later |
|---|---|---|---|
| **0.5.5** Screensaver preview shows the Bold clock at the panel's size<br>**0.5.4** Wide-font clock tile no longer overlaps (stacks under 600 px)<br>**0.5.3** Phone-width room cards no longer overlap; readable tiles on a light theme | Update notice survives the restart; shipped blueprints update themselves | Previews read the panel's own air-quality sensor and indoor values | Doorbell and gate pop-up on the panel |
| **0.5.2** Automatic update blueprint; Lumio empty and error screens; theme only on the Lumio dashboard | **Update now** row and version line on the Lumio dashboard | ROM update channel per board (V1s Ver 1, V1s Ver 2) | Backgrounds that follow the time of day |
| **0.5.1** Validator fix for `set_screensaver` | Listing in the default Marketplace (HACS) catalog, under review | More tests for the automatic update blueprint | Photo album management from Home Assistant |
| **0.5.0** Screensaver clock faces and scenes; clear ROM update messages | | | Pairing by the QR code on the device label |

## Timeline

```mermaid
timeline
    title Lumio Panel for Home Assistant
    section Shipped
        0.4.0 : Theme colour : Customizable screensaver
        0.5.0 : Clock faces and scenes : ROM update messages
        0.5.1 : Validator fix
        0.5.2 : Automatic update blueprint : Empty and error screens : Theme only on the Lumio dashboard
        0.5.3 : Phone-width fix : Light theme contrast : Previews closer to the panel
        0.5.4 : Wide-font clock tile fix
        0.5.5 : Bold clock size in the preview
    section In progress
        0.5.x : Preview details : Update now on the dashboard : Catalog listing
    section Next
        Planned : Panel's own sensors in previews : ROM channel per board
    section Later
        Ideas : Doorbell pop-up : Time-of-day backgrounds : Album management : QR pairing
```

## How an item moves

```mermaid
flowchart LR
    A[Idea or report] --> B[Planned]
    B --> C[In progress]
    C --> D[Tests and review]
    D -->|pass| E[Released as its own version]
    D -->|fail| C
    E --> F[Home Assistant shows the update]
```

## Tell us what you need

Open an issue on the [issue tracker](https://github.com/Felix-Nguyen05/lumio-ha/issues) to report a problem or ask for a feature. Reports with the integration version and a screenshot are the fastest to act on.
