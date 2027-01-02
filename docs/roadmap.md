# Lumio Panel roadmap

[Tiếng Việt](roadmap.vi.md) · [Changelog](../CHANGELOG.md) · [Releases](https://github.com/Felix-Nguyen05/lumio-ha/releases) · [README](../README.md)

Where the Lumio Panel integration for Home Assistant stands, what is being worked on, and what comes after.

| | |
|---|---|
| **Current version** | [0.10.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.10.0), released 2027-01-03 |
| **Requires** | Home Assistant Core 2026.11.0 or later |
| **How updates reach you** | Home Assistant shows a notice under **Settings → Updates** when Lumio Panel is installed from the Marketplace |
| **ROM updates through Home Assistant** | Open for all four panels on ROM 1.0.0 or later, with Lumio Panel 0.6.0 or later. V1s Ver 2 was tested on a real device; V1s Ver 1, P1 (4G) Ver 1 and P1 (4G) Ver 2 only in an emulator so far |
| **Page updated** | 2027-01-03, with every release |

## Now, next, later

**Now** is being built or tested. **Next** is planned and comes after it. **Later** is an idea we intend to do; its order can change. Nothing here carries a date: an item ships when it passes its tests.

| Area | 🔨 Now | ⏭️ Next | 💡 Later |
|---|---|---|---|
| **Devices in the home network** | Trying real Tuya devices and a real Luxpower inverter | | |
| **Dashboard and previews** | | Previews read the panel's own air-quality sensor and indoor values | Backgrounds that follow the time of day |
| **Panel features** | | | Doorbell and gate pop-up on the panel<br>Pairing by the QR code on the device label |
| **Distribution** | Listing in the default Marketplace (HACS) catalog, under review | | |

## Recently shipped

| Version | Date | What changed |
|---|---|---|
| [0.10.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.10.0) | 2027-01-03 | A button on the panel to call for help; any tile customized, in Home Assistant or on the panel; battery level and charging state of a panel; restarting the whole panel works; tapping a plug or switch card turns it on or off. Most of it needs Lumio Panel 1.2.2 |
| [0.9.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.9.0) | 2027-01-01 | Smoke, gas, carbon monoxide and water alerts that repeat until somebody presses I know; timers by voice; tell everybody at home; an Assistant entity for each panel; a self test and a picture of the screen; a Solar tile you arrange yourself, in Home Assistant or on the panel; experimental: one or more Luxpower inverters read by the panel, Tuya devices inside the home network |
| [0.8.1](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.8.1) | 2027-01-01 | A panel no longer asks for a new pairing when its network address goes to another panel |
| [0.8.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.8.0) | 2027-01-01 | Backups of every panel, for a new panel or another Home Assistant; calls between panels; a list of voices for the assistant to hear before you choose; more kinds of cards; choose which cards open full screen when tapped; update the integration right on the panel; no card is cut at the edge of a main screen that arranges itself. Many of these need Lumio Panel 1.2.1 |
| [0.7.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.7.0) | 2027-01-01 | A page of its own for every panel, chosen by picture; copy settings and send messages between panels; maintenance mode; a voice assistant that sets itself up, answers sooner and offers ready-made wake phrases; Often used on the Home page; a Guide page and pictures; panel temperatures; the Lumio dashboard no longer fails to open now and then |
| [0.6.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.6.0) | 2026-12-31 | Home and Lumio panels pages, all panels managed in one place; devices without a room no longer come to Home by themselves, with an Allow all switch; sound sets in the store; All off no longer turns off the Lumio panel; gates and garage doors open only when held for a second |
| [0.5.21](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.21) | 2026-12-27 | Knows Lumio Core 1.0.0 and does not offer an update that the panel cannot install yet; the privacy policy now explains registering your panel with Lumio |
| [0.5.20](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.20) | 2026-12-27 | Devices page on the Lumio dashboard; opening locks, doors and gates by voice is off until an administrator allows it; spoken sentences no longer go unanswered; a panel that was flashed again gets its settings and pictures back |
| [0.5.19](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.19) | 2026-12-25 | A panel can no longer change another panel's layout or sensitive settings; electricity cost uses the 5 residential tiers in force since 1 November 2026; tiles of battery cameras only load a picture when tapped (Lumio Panel 1.0.0) |
| [0.5.18](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.18) | 2026-12-24 | Panels in homes with many devices no longer connect and drop without end; panels get the port and address Home Assistant really uses |
| [0.5.17](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.17) | 2026-12-24 | Lumio no longer creates a dashboard or changes your own theme and Google Gemini settings; updates no longer hang on "installing" |
| [0.5.16](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.16) | 2026-12-22 | Lumio Core is updated only with the ROM |
| [0.5.15](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.15) | 2026-12-22 | Corrected the help text of the wallpaper action |
| [0.5.14](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.14) | 2026-12-22 | The dashboard no longer shows Home Assistant's raw error; fine grid layout, home screen wallpaper and two side bar switches for Lumio Panel 0.5.6 |
| [0.5.13](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.13) | 2026-12-11 | ROM updates know the Sunmi P1 (4G) |
| [0.5.12](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.12) | 2026-12-05 | Fast voice uses local Piper; optional Google Cloud speech-to-text |
| [0.5.11](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.11) | 2026-12-05 | Faster Vietnamese voice commands for brightness, fan speed, curtains and room temperature |
| [0.5.10](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.10) | 2026-12-05 | Cards no longer fail on incomplete data at first draw |
| [0.5.9](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.9) | 2026-12-05 | System updates follow the board inside each panel |
| [0.5.8](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.8) | 2026-12-05 | Dashboard cards do less work on every state change |
| [0.5.7](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.7) | 2026-12-04 | The Lumio dashboard shows the installed version and an **Update now** button |
| [0.5.6](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.6) | 2026-12-04 | The "updated" notice survives the restart; blueprints and Assist sentences that ship with Lumio Panel update themselves; running the update by hand with nothing new no longer restarts Home Assistant |
| [0.5.5](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.5) | 2026-12-04 | The screensaver preview draws the Bold clock at the size the panel uses |
| [0.5.4](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.4) | 2026-12-04 | The large clock tile no longer overlaps its weather column with wide fonts |
| [0.5.3](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.3) | 2026-12-04 | Room cards fit phone widths; tiles are readable on a light theme; previews are closer to the panel |
| [0.5.2](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.2) | 2026-12-04 | Automatic update blueprint; Lumio empty and error screens; the theme applies only to the Lumio dashboard |
| [0.5.1](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.1) | 2026-12-04 | Validator fix for `set_screensaver` |
| [0.5.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.0) | 2026-12-04 | Screensaver clock faces and scenes; clear ROM update messages |
| 0.4.0 | 2026-12-03 | Theme colour; customizable screensaver |

Every release, with full detail, is in the [changelog](../CHANGELOG.md).

## Timeline

```mermaid
timeline
    title Lumio Panel for Home Assistant
    section Shipped
        0.4 : Theme colour : Customizable screensaver
        0.5.0 : Clock faces and scenes : ROM update messages
        0.5.2 : Automatic update blueprint : Empty and error screens
        0.5.3 to 0.5.5 : Phone-width room cards : Light theme contrast : Previews match the panel
        0.5.6 : Update notice after restart : Self-updating blueprints
        0.5.7 : Update now on the dashboard
        0.5.8 : Lighter dashboard cards
        0.5.9 : System updates per board
        0.5.10 : Cards survive incomplete data
        0.5.11 : Faster Vietnamese voice commands
        0.5.12 : Local Piper voice : Optional Google Cloud STT
        0.5.13 : Sunmi P1 (4G) ROM channels
        0.5.14 : Dashboard loads in any tab : Fine grid layout : Home screen wallpaper
        0.5.17 : You add the dashboard yourself : Your Gemini entry stays yours
        0.5.18 : Panels stay connected in large homes : Follows the Home Assistant port
        0.5.19 : Panels cannot take over each other : New electricity tiers : Battery cameras rest
        0.5.20 : Devices page : Doors stay shut by voice : Settings come back after flashing
        0.6.0 : Home and Lumio panels pages : Devices without a room stay off Home : Sound sets
        0.7.0 : A page for every panel : Assistant sets itself up : Maintenance mode : Messages between panels
        0.8.0 : Backups for a new panel : Calls between panels : Voices for the assistant
        0.9.0 : Alerts until somebody answers : Timers by voice : Tell everybody at home
        0.10.0 : Call for help : Any tile your way : Battery of the panel
    section Now
        Distribution : Default catalog listing
        Devices at home : Trying real Tuya devices and inverters
    section Next
        Planned : Panel's own sensors in previews
    section Later
        Ideas : Doorbell pop-up : Time-of-day backgrounds : QR pairing
```

## How we ship

- **One fix, one version.** A fix is released on its own as soon as it is ready; it does not wait for other work.
- **Tested before release.** Each version passes the full test suite and an independent review before it is published.
- **Release notes say what changed.** Every release lists what was fixed, improved and added.
- **You stay in control.** Home Assistant tells you when a version is available. Installing it automatically is optional, through the automatic update blueprint.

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
