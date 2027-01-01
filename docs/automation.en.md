# Automating Lumio Panel

Technical contract: [automation-contract.md](automation-contract.md) (Vietnamese). New features switch on when the panel advertises support; older panels keep the basics.

## Notifications

- `notify.<panel>_message_on_the_panel` (`notify.send_message`): plain notification, every panel. Panels paired with 0.6.0 or earlier keep `notify.<panel>_notification`.
- `lumio_panel.send_notification`: adds `priority` and `tag`.
  - `priority: critical`: red banner, never auto-hides, **always audible**, even during night hours. A panel without support fails the call instead of silently downgrading.
  - `priority: silent`: no banner, no sound, only added to the notification list (pull-down panel). Older panels show it as a normal notice.
  - `tag`: a new message with the same tag replaces the old one (for example `door.front`). Older panels ignore it.
  - Normal notifications stay silent during the panel's night hours. At most 3 queued, duplicates merge.

```yaml
action: lumio_panel.send_notification
data:
  device_id: 0123456789abcdef
  title: Front door
  message: Open for 5 minutes
  priority: critical
  tag: door.front
```

## Device triggers, conditions and actions

In the automation editor pick **Device → your Lumio panel**.

| Kind | Items | Notes |
|---|---|---|
| Trigger | Presence detected / cleared | From the panel camera's motion sensor |
| Trigger | Screensaver started / stopped | From the `screen` sensor |
| Trigger | Card tapped, Scene activated, Unlock held, Page changed | Needs app support (`panel_events_v2`). Filter by `entity_id` or `page` |
| Trigger | Wrong PIN, Overheat, Update installed, Update rolled back | Every panel |
| Condition | Presence, Screensaver on, Kiosk locked, Overheated | |
| Action | Notify, Critical alert, Wake, Screen off, Show page, Speak | Critical alert and Show page appear only when supported. Page: `home`, `scenes` or a HA area id (e.g. `living_room`) |
| Action | Set screensaver preset | Only when the panel supports the custom screensaver (cap `saver_config`). Pick `scene`, `classic`, `photo`, `minimal` or `dashboard`; `photo` needs images in the library |

## Blueprints

Copy `blueprints/automation/lumio_panel/` into `config/blueprints/automation/`, or import each file from its `source_url`.

| File | Does |
|---|---|
| `night_hours.yaml` | Dims at night, then turns the screen off; wakes it in the morning |
| `presence_wake.yaml` | Wakes the screen when someone is in front of the panel (optional time window) |
| `door_open_banner.yaml` | Banner when a door stays open for N minutes, normal or critical |
| `alarm_triggered.yaml` | When the alarm goes `triggered`, every chosen panel gets a critical alert (red, always audible), wakes, opens the door camera (optional, `lumio_panel.show_camera`) and speaks. Unsupported steps are skipped |
| `away_all_off.yaml` | When nobody is home (`zone.home` = 0), turns off lights and switches in chosen areas and tells the panel |
| `auto_update.yaml` | At the run time (default 03:00), when the integration's update entity (usually `update.lumio_panel`, needs the Marketplace install) offers a new release: installs it, waits up to 15 minutes, restarts Home Assistant if enabled and reports the installed version once it is back (without the restart it reports old → new at once). A failed or timed-out install only notifies, without a restart. Failures name a short reason (install error / timed out). Skips during a backup or restore (Backup Manager state sensor) or while another update is installing |
| `screensaver_context.yaml` | Switches the screensaver preset by one entity: on (or someone home) uses one preset, off another. For a time of day pick a **Schedule** helper. E.g. `photo` with guests, `minimal` at bedtime. An `unavailable`/`unknown` entity, an attribute-only change (e.g. GPS) or an offline panel keeps the current preset. Default when on is `classic`; `photo` needs at least one picture |

### Screensaver actions (admin)

- `lumio_panel.set_screensaver` (`device_id`, `config`, `clock_style`): sends one C-019 patch, e.g. `{"preset": "photo"}` or `{"background": {"dim": 50}}`. `clock_style` (`digital`, `analog`, `solar`, `lunar`, `bold`) sets the clock face; panels without clock styles answer `unsupported`. Without `revision`, HA fills in the current one. Returns `{"revision": n}`.
- `lumio_panel.add_screensaver_image` (`device_id`, `media_content_id`, optional `use`: `image` or `album`): takes a picture from HA local media, normalizes it (JPEG ≤ 600 KB, fits 1280×720, no metadata), stores it and adds it to the panel library. Returns `{"id", "revision"}`.
- `lumio_panel.remove_screensaver_image` (`device_id`, `image_id`): drops a picture from the library; with none left the background turns to a colour.
- Common errors: `panel_offline`, `saver_stale` (someone just edited on the panel: reload and retry), `unsupported` (panel not updated), `library_full` (24 images, not counting those only kept for a backup), `too_large`, `unsupported_type`.

## Scenes

The panel's **Scenes** page lists `scene.*` and `script.*` from HA.

- Give the scenes you want a HA label named **`lumio`**. Once any entity has it, the panel shows only labelled entities, sorted by name. With no labels the panel behaves as before.
- To know which scene someone started from the panel, use the **Scene activated** trigger. A `scene.*` state trigger does not tell you who pressed it.
- Label filtering needs an updated app (proposal P-3). On older panels labels have no effect.

## Panel settings backup (T-139)

- The panel pushes its backup (layout, non-secret settings) to HA at `config/lumio_panel/backups/<panel>.json`.
- `lumio_panel.backup_config`: asks the panel to back up now, returns `saved_at`.
- `lumio_panel.restore_config`: the panel downloads its HA backup and applies it, returns `restored` (item count). No backup yet → `backup_missing` error.
- HA keeps the last two backups that differ. After a backup made by mistake, call `lumio_panel.restore_config` with `previous: true` to restore the one before the latest. The two then trade places: call it again with `previous: true` to go back to the one you just replaced. A second call while it runs → `busy` error. Only one backup → `backup_previous_missing` error, and that one stays as it is.
- Besides these two, HA keeps daily copies by itself, with a file to download and devices matched again on a new panel or another Home Assistant: the Lumio panels page, section Backup (C-060).
- Once the panel has restored it, HA shows a notification with the time that backup was saved. A backup from before HA kept the time gets a notification without one.
- Both are admin-only and need panel support (`backup_now`/`restore_backup`).
