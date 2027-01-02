# Changelog

This file records user-facing changes to Lumio Panel for Home Assistant. It follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and Lumio Panel uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.10.0] - 2027-01-03

### Added

- **A button on the panel to call for help.** Hold the red button for 2 seconds: the other panels sound and the phones are told again and again, until somebody presses I know. Whoever called sees how many panels and phones the call was sent to, and who has answered; when nobody could be told, that panel itself sounds. The button is off at first; turn it on at each panel under Settings › Connections › Calls and help. It only tells your family and does not call the emergency services. Needs Lumio Panel 1.2.2.
- **Customize any tile, not only the Solar one.** On the Devices page, open a device or touch a card in the column *On the panel*, then press *Customize this tile*: choose which rows of buttons an air conditioner, a light or a fan shows and drag them into order, hide the parts you do not need, give a switch the picture of what is plugged into it, and set a name and a color for this panel only. The panel itself draws the tile you see while you choose, and *Done* changes it at once. It works on a computer, on a phone and on the panel. A tile with an alarm always shows everything. Needs Lumio Panel app 1.2.2. In automations use the action **Customize cards** (`lumio_panel.set_card_look`).
- **Brightness of the panel's camera: Auto or Manual.** On Auto the camera takes in more light when the room is dark, so it notices who comes near more easily; on Manual you choose one of five levels. Change it on the page of the panel, under Display › Camera and sensor, or on the panel itself; both always show the same. The camera has no infrared light, so in complete darkness it sees nothing. Needs the Lumio Panel app 1.2.2; the level Brightest also needs ROM 1.2.2.
- **Battery level and charging state of a panel that still has its battery.** Turn on *Show the panel battery* at the panel, under Settings › Panel and updates › Power and heat, and Home Assistant has the battery percentage, the battery status (charging, full, plugged in but not charging, on battery) and a charging sensor, also for automations. The Lumio panels page and the page of each panel show it too. Turn it off at the panel and these sensors leave Home Assistant; Home Assistant cannot turn it on, because that takes reading the fire warning and entering the PIN at the panel. Leave it off where a power circuit replaced the battery: the level would be wrong. Needs Lumio Panel app 1.2.2.
- **Live conversation with Gemini Live.** The assistant has a second way to talk: back and forth as on a telephone, with answers almost at once; touch the screen to interrupt it. It still turns on lights and plays music. One switch changes the way, on the page of the panel, in the settings of the panel and in its pull-down; change it in one place and the others follow. It can have a voice of its own out of 30, or follow that of the assistant. Off at first. The first time it is turned on it says that your speech goes to Google, that it is charged to your Google key and that it is only for people aged 18 or over. A conversation lasts 5 minutes at most, and the whole home has 30 minutes a day; when Google cannot be reached the standard assistant answers. Not yet tried in many homes. Needs Lumio Panel app 1.2.2.
- **Type a wake phrase of your own,** when Home Assistant has the Alkove engine through Wyoming. Without it you pick one from the list as before.

### Changed

- **Tapping a plug or switch card on the panel now turns it on or off,** instead of opening a full screen page. To have it open as before, turn that on for the whole group on the page of the panel, under Appearance › Main screen, or for single cards on the Devices page; a good idea for a fridge, a router or anything that must not go off by mistake. A switch named after a gate or a roller door still asks you to hold its button for a second. Needs Lumio Panel app 1.2.2.
- **The Lumio pages have the letters of the panel.** The Home, Rooms, Lumio panels and Devices pages use Be Vietnam Pro, which comes with the integration and is loaded from your own Home Assistant. Cards you put on a dashboard of your own keep the letters of Home Assistant. The logo of the integration is the one of the current Lumio brand.
- **On a phone the buttons under "To do" no longer squeeze the words beside them.**

### Fixed

- **Restarting the whole panel from Home Assistant now works.** The *Reboot panel* button and the action `lumio_panel.reboot` were there before, but every panel answered that it could not. The panel is back in about a minute. It refuses, and says why, in the first 5 minutes after a start, while an update is being installed and during an alarm, so an automation cannot keep a panel restarting. Needs the Lumio Panel app 1.2.2 on the panel; for an older one the button is unavailable.
- **The picture from the camera of the panel is upright and wider than high.** It used to be upside down. With *Flip screen 180°* on, the picture turns too. If you turned this picture in Double Take, CompreFace or a dashboard card, take that turn out again. Needs the Lumio Panel app 1.2.2 on the panel.
- **The speaker of a panel stays "playing" for as long as the music plays.** It used to turn idle after two minutes of any longer track.
- **Music that goes on after an announcement shows as playing.** Home Assistant used to show the speaker as idle from there on. Needs the Lumio Panel app 1.2.2 on the panel.

## [0.9.0] - 2027-01-01

### Added

- **Smoke, gas, carbon monoxide and water leak alerts that repeat until somebody presses I know.** Every Lumio panel lights up and sounds, also from the screensaver and in quiet hours; phones with the Home Assistant app are told again and again, with an I know button. One press anywhere ends it for the whole home. The Home page shows the alert with the same button. Choose the sensors and the phones, and try it, on the Lumio panels page under Smoke, gas and water alerts. On by default for every smoke, gas, carbon monoxide and water sensor, except rain and plant sensors. Panels need app 1.2.1; an older one still shows one red notice.
- **Timers by voice.** Say "set a timer for 10 minutes", "set a 20 minute timer for pizza" or "set a timer for 1 hour and 30 minutes" to a panel, and that panel counts down and rings when the time is up, also while Home Assistant cannot be reached. "Add 5 minutes", "how long is left" and "cancel the timer" work too. Touch the countdown at the lower edge of the main screen to pause or cancel. Each panel has a Timers entity for automations. Nothing is lost when Home Assistant or the panel restarts. Needs Lumio Panel app 1.2.1 and Home Assistant 2026.12 or later.
- **Tell everybody at home.** Say "announce that dinner is ready" or "tell everyone we leave in ten minutes" to a panel, and the other panels show it in large letters and read it aloud. The Gemini assistant can do it for you as well. Voice assistants of other makers that can announce read it too. In automations use the action **Tell everybody at home**, for example when the washing machine is done. Large letters need app 1.2.0 or later.
- **An Assistant entity for each panel** tells whether its assistant is idle, listening, processing or responding, for automations such as turning the television down while somebody speaks to the panel.
- **Every number of your solar inverter, from a Lumio panel that reads it directly (experimental).** Enter a Luxpower inverter on the panel, and Home Assistant gets a device for it by itself: power, battery level, voltage, current in and out, energy today and in total, temperatures, status and fault codes. A home with more inverters enters each one, up to 10: each is a device of its own, and the energy tiles on the panel show the whole home. It works with the Energy dashboard of Home Assistant. Lumio has not been tried with a real inverter yet, so compare the numbers with its screen. Needs Lumio Panel 1.2.1 or later.
- **Voltage and current of the storage battery, for a Solar tile you arrange yourself.** On the panel, edit the Solar tile, choose *Customize*, and drag in the numbers you want: battery percentage, voltage, discharge current, power, today's kWh and more. Home Assistant finds the two sensors on the device of your battery; if it finds the wrong ones or none, pick them under Configure › Energy sensors, also when you use the Energy dashboard. Needs Lumio Panel 1.2.1 or later.
- **Customize the Solar tile in Home Assistant.** On the Devices page, touch the Solar tile and press *Customize this tile*. Drag the numbers where you want them, change the size, start from a ready-made tile, choose the house, its details, its power lines and the colors. The tile beside it looks as it does on the panel, with the live numbers of your home. It works with a mouse, a finger or the keyboard, and has Undo. Needs Lumio Panel 1.2.1 or later.
- **Your own house on the Solar tile.** Choose one of eight houses under *Customize* on the panel, and what stands around it: solar panels, battery box, power pole, electric car, power lines, day or night and the tone of the colors. Paint the walls and the roof in the colors of your home. Light runs along the power lines the way the power goes, faster with more power; choose its style, speed, thickness and colors, or let it stand still. Put it beside the numbers you want. Needs Lumio Panel 1.2.1 or later.
- **See whether a panel is all right, part by part.** Whoever stands at the panel runs the self test, in Settings › Panel and updates › Device info. It takes less than a minute and tries touch, speaker, microphone, camera, Wi-Fi, Home Assistant, power and temperature. Home Assistant shows the result on the page of the panel, under Panel and updates › Check-up, and as a diagnostic sensor. Sound and pictures of the test are neither kept nor sent. Needs Lumio Panel app 1.2.1.
- **Take a picture of the screen of a panel,** to go with a report of a problem. Administrators find the button on the same page. PIN entry, pairing codes and password fields are covered before the picture leaves the panel, and the panel tells whoever stands there. Home Assistant keeps the last picture in memory only. Needs Lumio Panel app 1.2.1.
- **Tuya devices that run inside your home network (experimental).** Tuya lights, switches, plugs, curtains, garage doors, air conditioners and sensors take their commands straight from Home Assistant, not through Tuya's servers, and without another integration. Press **Add device** at Lumio Panel, choose **Tuya devices at home**, and scan one code with the Smart Life or Tuya Smart app. The internet is needed only then, and when you buy or pair a device again. The devices show on the dashboard and on the panels like any other in the house. With Lumio Panel app 1.2.1 you can do it on the panel itself, in **Settings › Home devices › Tuya devices**: scan the code, see which devices do not answer, rename them, choose their room. Nothing runs until you add an account. Cameras, door locks, infrared remotes and Wi-Fi sensors on batteries stay in the Tuya app. So far this ran with simulated devices, not with enough real ones.
- **Help Lumio see which features are used, only if you agree.** With *Send periodic usage stats* on, Home Assistant sends counts by kind to the Lumio server once a day: which pages are opened, which kinds of cards are tapped, which features are used or left unfinished, which options are on. No device names, room names, times of taps or speech. The privacy policy is now version 2, so panels that agreed before are asked again; until then nothing is sent, and old figures that were never sent are deleted. Needs Lumio Panel 1.2.1 or later.
- **A reminder while Home Assistant runs a version with known security holes.** Versions before 2026.12.2 have critical ones. Repairs in Home Assistant says so and where to update, and the message goes away after the update. The Lumio Panel app 1.2.1 reminds you on the panel too, once a week.
- **Three more things with pictures on the Guide page:** connect a solar inverter, add Tuya devices, test a panel when something seems wrong.

### Fixed

- **Some Vietnamese sentences with "cho" are understood now,** such as "gọi cho phòng bếp" (call the kitchen). The sentence files of Lumio used to overwrite parts of each other.
- **The Lumio dashboard no longer offers a version of the integration older than the one that runs.** After a newer version was copied straight into Home Assistant, the Lumio panels page kept offering the one the Marketplace knew.
- **Only the blades turn on a fan tile of the dashboard.** The whole picture used to go round, its foot circling the blades. A ceiling fan now has a picture of its own, seen from below: it is known by a `ceiling-fan` icon in Home Assistant or by its name, such as "Living room ceiling fan".
- **Feedback and problem reports you send now reach Lumio.** The receiving end was not running before, so reports stayed in the outbox.
- The page of a panel calls three groups by the names on the panel: Look, Connections, Panel and updates (English only).
- One unknown figure no longer drops the whole day, or the whole crash report, of a panel.

## [0.8.1] - 2027-01-01

### Fixed

- **A panel no longer asks for a new pairing when its network address goes to another panel.** With two panels in a house, the router may give the old address of one to the other. Home Assistant then called the wrong panel and said that the old one had to be paired again, and its entities were gone until Home Assistant restarted. It now waits, finds the new address by itself and connects again.
- An entry that shows an error loads again too when Home Assistant sees its panel at a new address, and the request for a new pairing goes away.
- The **Backup** section tells two panels with the same name apart by room or number, as the rest of the page does.
- For a panel without a copy, the page says that the first one is made about 10 minutes after the panel connects.

## [0.8.0] - 2027-01-01

### Added

- **Backups of every panel, for a new panel or another Home Assistant.** Home Assistant now keeps copies of the settings and the cards of each panel by itself, each day and after every change. When a panel breaks, pair the new one, pick the old panel from the list, and the new one gets its settings and its cards within a minute or so.
- **Moving to another Home Assistant:** on the Lumio panels page, under **Backup**, press **Download file**, and open that file on the same page over there. Lumio finds your devices again even when their entity IDs are different, first by the device itself, then by name and room. A preview shows which ones it found, which ones to check and which ones are missing, and you can pick another device or remove the card before anything changes. What is missing keeps its place. **Undo** brings the panel back.
- The file has the names of your devices and rooms. It has no PIN, Wi-Fi password, access token or key of the assistant. Photos added directly on a panel are not in it. What needs your consent, such as the wake phrase, is not switched on by a restore. For administrators. Works with Lumio Panel 1.1 or later; 1.2.1 saves a few more settings.
- **More kinds of cards for the Lumio panel.** Lawn mowers, sirens, buttons, selects, numbers, timers, people, calendars, to-do lists, doorbells and sensors of any kind can be added from the Devices page. Only mowers and sirens come to the screen by themselves; the others show where you put them. Needs Lumio Panel 1.2.1 or later.
- **Pick the voice of the assistant from one list, and hear it first.** The page of a panel, under Sound, lists every voice Home Assistant has for the language of the assistant: Piper, the voices of Gemini, Google Cloud, Google Translate and any other engine you have set up. Press **Listen** to hear a voice on your phone or computer, filter by women or men, tap to choose. **Automatic** stays the default and reads with the fastest voice there is; the Gemini voices sound more natural but take a few seconds longer for each answer and count towards the quota of your key.
- The same list is in the panel's options, and on the panel itself from Lumio Panel 1.2.1 on. Change the voice in any of them, or on the Assist page of Home Assistant, and the others follow. For automations, `lumio_panel.configure_voice` takes the field `reader`; the old fields still work.
- **Choose which cards open full screen when tapped.** Turn it off for all plugs and switches, or another group, on the page of the panel under Appearance › Main screen; or card by card on the Devices page and under Device tiles, where you also resize and arrange them. With it off, a stray touch opens nothing and switches nothing, and the buttons on the card still work. Change it on the panel or in Home Assistant and the other side follows at once. By default every card opens as before. Also as the action `lumio_panel.set_card_tap`. For administrators. Needs Lumio Panel 1.2.1 or later.
- **Update the integration and restart Home Assistant right on the panel.** Settings › Device and updates › Updates shows the version of the integration that runs and the newest one. Both buttons ask for the PIN and ask again before they act; after an update the panel does not restart Home Assistant by itself. Needs Lumio Panel 1.2.1 or later, and the integration installed from the Marketplace or HACS.
- **Call another room from a Lumio panel.** Talk from one panel to another through your own Home Assistant, which passes the sound on, does not keep it and sends none of it out of your home. Call from the pull-down of the panel, from the new **Call a room** card, or tell the assistant "call the kitchen". The other panel rings, and its microphone opens only after somebody there taps **Answer**. One side speaks at a time so that two panels near each other do not howl; hold a button to go first. To hang up by voice, say the wake word and then "end the call". It is off until you turn it on at both panels, under Settings › Connections. Needs Lumio Panel 1.2.1 or later on both.
- **See what is new before you update the ROM.** The ROM update in Home Assistant now links to the page of that release.

### Changed

- In the panel's options one field, **Voice of the assistant**, takes the place of **Reading voice** (fast or natural) and **Gemini voice**. What you had chosen stays.
- Sensors, people, calendars and timers on Lumio's pages have the icons and the words of the cards on the panel.

### Fixed

- **No card is cut at the edge of a main screen that arranges itself.** Wide cards, such as lights, covers and cameras, now come before the small ones. A main screen you arranged yourself stays as it is.
- **Dialogs on the Lumio dashboard no longer close by themselves** when a room, a device or an entity changes in Home Assistant. The whole dashboard used to load again after every such change, so copying settings to several panels, or updating them one after the other, could stop halfway.

## [0.7.0] - 2027-01-01

### Added

- **Each panel has a page of its own.** The panel's screen on the left, and six groups with the names and the order of Settings on the panel: Appearance, Display, Sound, Connection, System, Device and updates. The kind of main screen, theme, colour, wallpaper, screensaver, camera mode and which way up are chosen by picture. A search box finds a setting, and four tiles tell Wi-Fi, power, temperature and new versions at a glance. It works on a phone. Open it from the Lumio panels page, or press **Visit** on the device page of Home Assistant, even without a Lumio dashboard.
- **Add a wallpaper right on that page,** from your phone or computer.
- **Copy the look of one panel to the others.** On the Lumio panels page, press **Copy to…**, choose the panels and what to copy: layout, theme colour, screensaver, wallpaper. A preview says what will change before anything does. Name, room, volume, PIN, Wi-Fi and language of the other panels stay. **Undo** brings a panel back within 7 days; photos added directly on a panel are only deleted if you agree, and do not come back. Also as the actions `lumio_panel.copy_settings` and `lumio_panel.undo_copy`. Works with the Lumio Panel app you already have.
- **Messages between the panels.** Type a line on one panel and it shows large in the middle of another until somebody taps **Got it** or **Reply**. Write to one panel, some, or the whole home; the Lumio panels page does the same. Whoever gets it sees the name of the panel or the person it came from. In quiet hours it waits without a sound. Lumio does not store what is written and sends none of it out of your home. The panel that gets it needs Lumio Panel 1.2.0 or later; an older one shows an ordinary notice.
- **One theme and one sound set for the whole home, from the Lumio panels page.** Its section for all panels says which theme and sound set they use; **Change** opens the store at that shelf with every panel already ticked. For administrators.
- **Maintenance mode for a panel.** Press **Maintenance** on the Lumio panels page, say why and how long, and the panel only shows that it is under maintenance, so nobody switches anything while somebody works. Smoke, gas, water leak and alarm warnings and the doorbell still show. End it here, or with the Settings PIN on the panel, which also works without Home Assistant. Turning it on or off sends nothing to your devices. For automations there are a **Maintenance mode** switch and the action `lumio_panel.set_maintenance`. For administrators. Needs Lumio Panel 1.2.0 or later.
- **Two questions after pairing, and everything is set up.** The dialog goes on with the room the panel hangs in and the voice assistant, then lists what works and what is missing, with a button to try the assistant. Open it again at any time with **Quick setup and check** in the panel's options.
- **The voice assistant sets itself up.** Paste a Google AI Studio key and say whether the panel should answer to "Okay Nabu". On Home Assistant OS, Lumio installs openWakeWord and Piper from the official app store and connects them; elsewhere it says what to run. With Lumio Panel 1.2.0 or later, there is no switch left to turn on at the panel. The microphone only stays open if you turn that on.
- **The voice assistant answers sooner.** What you say goes to Google at the pause that ends your sentence instead of after the full silence. If you go on, Lumio sends the whole sentence again, so nothing is cut off. A sentence with many pauses uses a few more requests of your key.
- **One set of assistant settings for the panel and Home Assistant.** Change the name, rules, language, wake phrase or continuous conversation in either place and the other follows at once. On the panel this needs Lumio Panel 1.2.0 or later.
- **Turn the wake phrase on or off and pick a ready-made one,** such as "Okay Nabu", with no training. It stays off until you turn it on; then the panel's microphone is open while its screen is on.
- **Pictures where you need them.** Pairing, choosing the room, changing Wi-Fi, the electricity price, a new address, starting maintenance and the assistant pages all have a picture; the ones of the panel are its real screens with a number where to touch. The assistant pages also show how to get the Google key, step by step.
- **A Guide page on the Lumio dashboard.** Eight things people ask most, from arranging the main screen to a panel that is offline, each with pictures, the steps and a button that opens the right place. People who are no administrator see the four they can do.
- **Add the Lumio page to the sidebar with one click**, from the end of that dialog, the notification after pairing, or the panel's options.
- **Name and room are chosen only once.** What you pick while setting up the panel goes to Home Assistant, and a room picked in Home Assistant is already selected on the panel. A name or room you set in Home Assistant always stays, and entity IDs do not change. Needs Lumio Panel 1.2.0 or later.
- A repair says when "Okay Nabu" is on but nothing on Home Assistant can hear it, and installs openWakeWord where that is possible.
- **The cards of a panel can be changed.** The store has a Card sets section: change the frames, pictures, buttons and lettering of the cards on one panel or in the whole home, try them first, and press Undo if you do not like them. Needs Lumio Panel 1.2.0 or later. Locks, the alarm, smoke, gas and water leaks always keep the pictures of the panel.
- **Whole sets for the holidays, and new standby screens.** The store has a Seasons section: one set changes the colours, wallpaper, cards, sounds and standby screen of a panel in one go, and the old look comes back when you remove it. A panel can put the set of the season on by itself; you can turn that off on the panel. The Standby screens section has each moving scene on its own. Needs Lumio Panel 1.2.0 or later.
- **Often used, on the Home page.** What your home switches most, on a Lumio panel or in Home Assistant, shows up near the top by itself, starting with what you use at this time of day. Lights, switches, fans and air conditioners turn on or off with one touch; locks, doors and gates only open their dialog. It starts empty: switch something twice and it appears. The counts are for the whole home, do not say who pressed, and are not sent anywhere.
- **A Whole home card for the panel.** It counts the lights, air conditioners, locks, cameras, gates, covers and fans of your home. Where nobody has arranged the Home page it appears under the clock by itself; elsewhere add it on the Devices page. Needs Lumio Panel 1.2.0 or later.
- **Three new cards: a clock face, the lunar calendar and a countdown.** The countdown runs to Lunar New Year, Mid-Autumn, Christmas and nine other holidays, or to a day of your own that you set on the panel. Add them and change their style in the layout editor. Needs Lumio Panel 1.2.0 or later.
- **Temperatures of the panel.** The processor (SoC), the inside of the case, the circuit board, the power chip and the Wi-Fi chip each have a sensor now, under Diagnostics on the device page. The Lumio panels page shows the first two. The panel already measures them to protect itself, so this adds no work and no new service there. Works with the Lumio Panel app you already have. A zone sensor you had turned on keeps its entity ID and history.

### Changed

- **The device page of Home Assistant is in groups.** Names of entities now start with their group, such as "Screensaver · Clock" or "Camera · Mode", so what belongs together stands together and no two have the same name. Entity IDs of paired panels stay, automations need no change, and names you gave stay too. Panels paired from now on get entity IDs from the new names.
- The layout selects **Spacing** and **First page** are turned off because panels no longer use them. Turn them on again on the entity page if an automation needs them. **Layout style** is now under Diagnostics.
- **The assistant settings fit on one page.** What few people need is under **More settings**. Everything you chose is kept.
- **Conversations last longer.** The panel waits 8 seconds for your next question instead of 6, and a conversation takes up to 10 questions instead of 5. A value you chose yourself is kept.
- Removed the actions `lumio_panel.collect_logs`, `lumio_panel.rollback` and `lumio_panel.set_dev_mode`: no version of the app ever carried them out. If an automation still calls one, delete that step.

### Fixed

- Tiles of switches and helpers named like "Ceiling fan", "Door lock" or "Living room curtain" show the right picture in Home Assistant, as they do on the panel, instead of an "i".
- **The Lumio dashboard no longer fails to open now and then.** When the browser loaded Lumio's files before Home Assistant's own, the page showed "Timeout waiting for strategy element" instead. Releases up to 0.6.0 have this too.
- **Home Assistant finishes starting sooner when a panel listens for its wake phrase.** It used to say it was starting for more than 5 minutes after every restart, and automations that run at start waited as long. 0.6.0 has this too.
- Kiosk lock and Share analytics (when off) show an icon again.
- A speech-to-text engine or voice you picked on Home Assistant's own Assist page is no longer changed back when you save another Lumio setting.
- Removing a panel and pairing it again no longer leaves one more "Lumio" assistant in the Assist list.
- **Piper no longer reads Vietnamese with an English voice.** Lumio now names the voice when it chooses Piper. An assistant that already uses Piper gets the right voice the next time you save its settings.
- Two assistant settings changed right after each other are both kept. The second one could undo the first.
- A panel that was off when the voice assistant was set up now gets the settings as soon as Home Assistant connects to it after a restart.

### Upgrade notes

- **Restart Home Assistant after the update.**

## [0.6.0] - 2026-12-31

### Upgrade notes

- **Restart Home Assistant after the update.**
- **The Home page of a panel may show fewer tiles.** Where nobody has arranged it, only devices with a room remain. If you miss one, give it a room in Home Assistant, or turn on **Allow all** on the Lumio panels page.

### Added

- **A Home page, the first page of the Lumio dashboard.** It opens on what needs a look (smoke, gas, water leaks, open doors, unlocked locks, low batteries, devices that are offline), your scenes, the rooms and what is on. Turn off the lights of a room or of the whole home with one touch, and press **Turn back on** if it was a slip.
- **A Lumio panels page to manage all panels in one place.** It tells you which panel is offline, too hot, on weak Wi-Fi or has an update. One button updates the app on all of them, one panel after the other. Set brightness and volume, turn the screens on or off and send a message to all panels at once.
- **The sounds of a panel can be changed.** The store has a Sounds section: choose a sound set for one panel or for the whole home, and listen to it on the panel itself. Needs Lumio Panel 1.1.0 or later; the Warm wood set is built in. The alarm sounds the same with every set.
- **Robot vacuums, water heaters, valves and more alarms on the panel.** With Lumio Panel 1.1.0 or later, the Devices page and the layout editor let you add robot vacuums, water heaters, water valves, smoke, gas, carbon monoxide and water leak sensors, presence sensors and fine dust (PM2.5) sensors. A panel that cannot draw them yet is not offered them.
- **ROM updates through Home Assistant.** Once Lumio publishes a ROM for your device version, Home Assistant downloads it and offers it in the panel's **ROM** update entity. This works from ROM 1.0.0 on. Lumio has not opened it for any device version yet; a new ROM is still installed by cable. The download starts only when a panel needs it, stays out of your backups, and a repair tells you if the disk is too full.

### Changed

- **Devices without a room no longer come to the Home page by themselves,** on the Lumio panel and on the dashboard. Give a device a room in Home Assistant and it appears, or press **Review** to pick it by hand. A Home page you have arranged stays as it is, and **Tidy up** on the Lumio panels page takes the cards without a room off it, for you to look at before you save. Smoke, gas, water leaks and alarms always show. To have everything as before, turn on **Allow all** on the Lumio panels page.
- **A tidier Lumio dashboard.** The tabs are now Home, Rooms, Lumio panels and Devices, plus the store when there is one. The settings of a panel open from the Lumio panels page instead of a tab for each panel. Rooms shows one room at a time, picked from the buttons at the top, in Home Assistant's order of areas. Users who are not administrators no longer see the Devices tab, because they cannot save there. Old links still open.
- **Gates, doors and garage doors on the room card open only when you hold the button for one second,** as on the Lumio panel. Closing and stopping still take one tap. Curtains are unchanged. If a gate looks like a curtain, open it in Home Assistant and set **Show as** to Gate.
- Panels that share a name are told apart by their room or a number on every page. The Lumio panels page suggests naming them.
- The temperature of a room comes from the sensor you chose for its area in Home Assistant, or else is the mean of its sensors without fridges and water heaters.
- **The theme store takes themes and icon sets from their own repository, [lumio-themes](https://github.com/Felix-Nguyen05/lumio-themes).** Update this integration to see them.
- The theme store accepts themes with a light and a dark half. A panel stays dark until you choose Automatic or Always light in its Settings.

### Fixed

- **All off on the room card no longer turns off the Lumio panel.** It used to switch off the screen, the screensaver and the touch sounds of a panel in that room, and the configuration switches of other devices. It now turns off lights, sockets, fans, air conditioners, humidifiers, speakers and TVs only, and offers **Turn back on**.
- One device that cannot be turned off no longer makes the command fail for the whole room.
- In Vietnamese, smoke, gas, leak and motion sensors on the room card say what they mean instead of Home Assistant's general "Trống".
- Gates, garage doors, windows and awnings have their own icon instead of a curtain.
- The Devices page opens with a panel that is online when you have not chosen one.
- The Devices page no longer says "No Lumio panel yet" when panels are paired but run an old app.

## [0.5.21] - 2026-12-27

### Changed

- **The privacy policy explains “Register this panel with Lumio”.** The setting is on Lumio Panel 1.0.0 and is off by default. The policy now says what the panel sends and when, what Lumio can do from afar, and how to turn it off and delete the data. The analytics part has not changed, so panels do not ask again.
- The README says that updating the app over the network on the Stable channel is not open yet; a new ROM is installed by cable with LumioFlasher.

### Fixed

- Home Assistant knows Lumio Core 1.0.0. When an update needs a newer Core, Home Assistant does not offer an update that the panel cannot install yet.

## [0.5.20] - 2026-12-27

### Upgrade notes

- **The voice assistant on the panel no longer opens locks, doors, gates, roller doors, or covers without a type.** Locking and closing still work. To allow opening by voice, an admin turns it on per panel and picks each device. If a curtain is refused by mistake, open it in Home Assistant and set **Show as** to Curtain.
- **Update this integration and restart Home Assistant first, then update Lumio Panel to 1.0.0 once it is released.** The door check is part of the integration; an older version of it does not check yet.

### Added

- **A Devices page on the Lumio dashboard.** It lists every device of your home, shows which ones are on the panel and on which page, and why some cannot be. Search or filter, press **Add** or **Remove**, look at the drawing of the panel beside it, then save. It works on a phone too. With several panels, choose the panel at the top. Everybody can look; only administrators can change the layout.
- **A switch for opening locks, doors and gates by voice,** off by default and checked in Home Assistant itself, not by instructions to the assistant. Going through a script, scene or automation is refused too, and the assistant tells you to touch the screen. Lumio cannot recognise a gate that opens with a switch, button or script by itself: mark those as doors on the Devices page, for each panel. When a new panel takes the place of an old one, this switch turns itself off; the list of doors stays. Zigbee groups of locks or gates are not tested with real devices yet.

- **"What day of the week is it?" in Vietnamese** ("hôm nay thứ mấy") is answered by Home Assistant itself, without asking the AI. The date and the time already were.
- **Sensors for the energy tiles of a coming Lumio Panel version.** Lumio takes solar, grid, home battery and home use from Home Assistant's Energy dashboard by itself, whatever the brand. In the new option **Energy sensors** you can choose them yourself, for example for a home-built system with several arrays; one setting applies to all panels. An hour without data stays empty instead of counting as 0. If the home sends power to the grid but is not set to sell, Home Assistant shows a repair, because today's home use is then too high. Older panels are not affected.
- **Energy tiles in the layout editor.** For panels that support them you can place the Solar and Home use tiles and choose their display style and house in Home Assistant. On fine grid pages this is the only place to change the style.
- **Home Assistant decides the update channel of the panel app.** With a coming Lumio Panel version, the panel takes the channel you chose in **Configure › Firmware source** each time it connects, and it can no longer be changed on the panel. Before, a panel set to beta could install beta versions that Home Assistant did not show. If a panel keeps another channel for a minute, Home Assistant shows a repair.
- **The result of the last update stays visible.** The app and ROM update entities also show from which version to which it went and when, even after the panel restarts, and a new sensor shows when the panel last checked for updates (needs a coming Lumio Panel version).
- **A panel tells you once when a new ROM is available,** with a message on its screen. Each version is announced once per panel (needs Lumio Panel 1.0.0).
- **A panel's diagnostics file has the timing of its last 20 voice turns:** when it finished listening, understanding and answering, and how the turn ended. It never holds what was said. The list is lost when Home Assistant restarts.
- **Humidifiers and dehumidifiers in Lumio rooms.** Their tiles show the humidity, what the device is doing and the target; the larger ones change the target and the mode. You can place them on a panel page too; the panel shows them from Lumio Panel 1.0.0.
- **Groundwork for the Lumio store,** with downloadable themes and icon sets. The page stays hidden in this version; it opens with a later version of this integration, on panels with Lumio Panel 1.0.0.

### Changed

- **The Lumio dashboard now opens on Devices;** each panel keeps its own tab. In the layout editor **Choose devices** takes the place of the long **Add a tile** list and opens that page for the page you are editing. A dashboard you took control of does not change.
- **Only an admin can set or change the Google key,** in Home Assistant. A panel can no longer send one. Lumio Panel 0.5.0 and newer never did.
- **The assistant's settings now say what goes to Google** and how a free key differs from one with billing.
- **When Google's free requests are used up, the panel is told so** instead of reading an English error aloud. Home commands that Home Assistant understands itself do not use the assistant's requests. If Gemini also does the listening (the default), every spoken sentence needs a request of its own; choose another speech-to-text to keep home commands when the quota is gone.
- When a panel refuses an update because its ROM is too old, Home Assistant now says to flash the newer Lumio ROM by cable once, instead of showing the code NEEDS_NEWER_UPDATER.
- The actions *Roll back panel software*, *Collect panel logs* and *Set developer mode* now say that no panel supports them yet.
- When a panel cannot install an update, Home Assistant now says where on the panel to find the reason, instead of showing an error code.
- **A Lumio Panel version made for some panel models only is not offered to the others.**

### Fixed

- **Some spoken sentences got no answer at all.** Google sometimes never replies to a listening request. When Gemini has not replied 3 seconds after you stop speaking, Lumio now sends the same recording once more and uses whichever reply comes first. Your command is still carried out only once. If there is no answer 9 seconds after you stop speaking, the panel gets a clear error instead of waiting; if neither request gave a text and Google refused one of them for quota, the error says that. A slow turn can use one more listening request, about 9 % more in all; a free Gemini key allows 15 requests a minute. After Google refuses a request for quota, Lumio sends no second one for a minute. The diagnostics file shows how many requests a turn needed and which of them Google refused for quota.
- **The wake word did not work when openWakeWord was installed after turning it on.** Lumio now takes the engine by itself as soon as it runs, with the engine's default phrase if you did not choose one.
- **Piper was not used when it became ready after the voice settings were saved.** With the Fast voice, the assistant now moves to Piper by itself, and back to Google Translate or Gemini only when Piper is removed. A voice you picked yourself in the Assist pipeline is kept. If you chose Google Translate or Gemini there before this update, the assistant may move to Piper once; choose it again and it stays.
- **The layout editor could not save a page with a tile that has no data,** for example the Weather tile when Home Assistant has no weather entity, or a device that was deleted from Home Assistant. The tile now shows "Unknown" and **Save to panel** keeps working.
- **A panel that was flashed again or reset could not get its settings back.** When you paired it and picked the old panel it replaces, **Restore from HA** on the panel found no backup. The backup now goes with it.
- **A panel that was flashed again lost the pictures you sent from Home Assistant.** When you pick the old panel it replaces, Home Assistant now sets its last wallpaper again by itself, and its screensaver if that used pictures from Home Assistant. This happens once, and only if you have not chosen another one on the panel yet. Home Assistant must have seen the wallpaper after this update, so update before you flash. Pictures that a settings backup needs are kept as long as the backup is, and do not count towards the limit of 24. Removing the panel from Home Assistant still deletes its pictures.
- **A panel that was flashed again and got a new address was set up as a new one if you just pressed Submit.** Home Assistant now asks you to choose between the new and the old panel in that case.
- **Pairing again from the old entry of a panel that was flashed again said there was no connection.** It now says that the panel changed and where to add it.
- **After upgrading from 0.5.16 or earlier, a panel that was removed and added again could not change its assistant's name and instructions.** Lumio now recognises the assistant it made. This works for panels removed after this update.
- **Saving a backup by mistake replaced the only one.** Home Assistant now keeps the last two that differ. Run the action **Restore panel settings** with **Use the previous backup** turned on to restore the one before; run it again to go back to the one you just replaced. Once the panel is done, a notification says when that backup was saved.
- **Camera video could freeze on one picture while it still said "Live" and kept Home Assistant busy.** It happened after a camera behind go2rtc, Frigate or a similar relay restarted while somebody watched.
- **Battery cameras could still be woken by a panel that missed your choice.** Home Assistant now sends the **Cameras on the panel** choice again when the panel was busy.
- **The Lumio room card kept waking battery cameras.** Next to a battery sensor, a camera now loads a picture only when you press refresh or open it.
- **Old statistics could stay in Home Assistant for longer than 30 days.** If you agreed to send statistics and Lumio's server could not be reached five times in a row, the daily clean-up stopped until the server answered and an error was logged every hour. The clean-up now always runs.

## [0.5.19] - 2026-12-25

### What to do when you upgrade

- **An automation, script or dashboard uses the panel's own battery sensor, or the states `battery` or `wall_dummy` of its *Power source* sensor:** remove that part. It stops working with this update.

### Added

- **Video of cameras that only offer a stream.** With a Lumio Panel version that supports it, cameras with an RTSP or similar stream, whatever their brand, now play full screen instead of showing single pictures. Home Assistant converts the video while someone watches; panels watching the same camera share it. At most 2 cameras are converted at once in the whole house; change this in the new option **Camera video**, where 0 means pictures only. Above that number, or when Home Assistant is busy, the panel shows refreshing pictures. Each panel plays one video at a time; when nobody touches its screen for 10 minutes, the video turns into pictures until you tap to resume. Cameras that only offer WebRTC still need the Home Assistant app.
- When a panel goes back to its previous ROM, Home Assistant shows a repair that says which ROM it runs now, which one it left and why. The ROM update entity no longer offers the version the panel left; a newer one is offered as usual (needs Lumio Panel 1.0.0).
- Failed ROM updates show a plain sentence instead of a code when the panel refuses a version it already went back from, or when recovery reports E1 to E5.

### Changed

- **Camera tiles on the panel refresh every 3 seconds instead of every second.** For many cameras Home Assistant has to run a conversion for each picture, which made every second too heavy. Cameras that are slow or failing are asked less often. Needs a Lumio Panel version that plays camera video.
- **Panels count as running on direct power.** The panel's battery sensor and battery temperature sensor are removed, and *Power source* always shows *Direct power*, also for panels that run an older Lumio Panel. *Supply voltage* stays.
- **A ROM update is no longer refused below 30 % battery.** The panel checks its power supply itself before it installs.
- **Electricity cost (EVN): the default VAT follows the date.** It is 8% through 31 December 2026 and 10% from 1 January 2027, when the reduced rate ends. If 8% is in the options you saved, Lumio does not change it by itself: from that day Home Assistant shows one repair where you switch to 10% or keep 8%. Please check your bill.
- **An update that the panel cannot take yet is no longer offered:** one that is prepared but not open to any panel, or one that needs a newer Lumio Core than the panel has (Lumio Core comes with the ROM). Before, Home Assistant showed it as available, and the panel refused to install it.

### Security

- **One panel can no longer take over another.** From one panel, including the scripts and scenes you start on it, you can still use another panel's backlight, brightness, theme colour, volume and screensaver, wake its screen and show a normal message on it. Anything else there is refused, such as changing its layout or camera settings, reading aloud and critical alerts. A script that tries stops at that step. Saved colour templates are shared, so any panel can still edit them.
- **Only administrators can revoke a panel's access, restart its app or the device, or change "Show settings on the panel".** This includes scripts started by other users.
- **Automations written by an administrator still run in full, whichever panel starts them.** If something you need is refused, use an automation or an administrator account; give an automation that does something sensitive a condition.
- This does not change who can watch cameras: every account in your Home Assistant can still see the cameras you added to it.

### Fixed

- **Electricity cost (EVN) used the old tariff.** The default is now the 5 residential tiers in force since 1 November 2026 (QĐ 2892/QĐ-BCT). Homes still on the old default move to it by themselves; tiers you edited stay as they are.
- **An energy sensor in Wh or MWh showed wrong use and cost,** 1,000 times too high for Wh. It is now converted to kWh.
- **Camera tiles on the panel drained battery cameras** by asking for a new picture every second. With Lumio Panel 1.0.0 or later, the tile of a camera with a battery sensor only loads a picture when you tap it. Add or remove cameras in the new option **Cameras on the panel**. Other cameras still refresh by themselves.

## [0.5.18] - 2026-12-24

### What to do when you upgrade

- **A panel is stuck on "Connecting to Home Assistant" while Home Assistant already lists it:** update, restart Home Assistant and wait a minute. You do not have to pair the panel again or change anything on it.
- **A panel that gets a corrected address shows all devices again.** If you had chosen which devices it shows, choose them once more on the panel. Panels whose address stays the same keep your choice.

### Fixed

- **Panels could connect and drop again without end in a home with many devices.** Home Assistant joined the lists of devices and entities into one message that was too large for Lumio Panel 0.5.6 and earlier. It now sends panels each list on its own; browsers and other apps are not affected. In a very large home, with roughly 1,300 devices or 6,000 entities, a single list is still too large for those panel versions; that needs a later Lumio Panel.
- **Home Assistant moved to another port, such as 80, while its local network URL (`http://` with its IP address or a `.local` name) kept the old one:** panels now get the port Home Assistant really uses. A port that still answers is kept, so a reverse proxy or a Docker port mapping keeps working.
- **An `http://` local network URL that ends in `.local`:** panels cannot look up such names, so they now get the IP address behind it.

## [0.5.17] - 2026-12-24

### What to do when you upgrade

- **Lumio no longer creates a dashboard.** The one you have stays and keeps working. Only a home without one has to add it, once: **Settings → Dashboards → Add dashboard → Lumio**.
- **Most homes do not have to do anything.** The Lumio dashboard keeps its colours and the voice assistant keeps working; you can still change its name, rules and key in Lumio.
- **You edited the Lumio dashboard yourself (Take control), or use the Lumio theme elsewhere,** for example in your profile or on another dashboard: check that `configuration.yaml` contains the two lines below, which Home Assistant's default configuration has. If yours does not, add them and restart Home Assistant; otherwise those places show Home Assistant's own colours.

  ```yaml
  frontend:
    themes: !include_dir_merge_named themes
  ```

### Changed

- **Lumio no longer creates a dashboard.** Add it once in **Settings → Dashboards → Add dashboard → Lumio**; the last pairing screen, the integration's options and the README show how. A dashboard created by an earlier release, and its **Lumio** sidebar entry, stay as they are and keep working. The **Lumio dashboard** option is removed: manage that dashboard in **Settings → Dashboards**. If you had turned the option off, `/lumio` now opens the dashboard again instead of a "turned off" notice; it stays out of the sidebar.
- **The Lumio theme is now a file**, `/config/themes/lumio_panel.yaml`, which Lumio writes, updates and deletes with the last panel. If Home Assistant does not read that folder, the Lumio dashboard uses the same colours built into its cards.
- **Lumio no longer changes your own Google Gemini entry.** It changes only a Gemini entry it created itself. If the key you enter already belongs to an entry of yours, Lumio uses the conversation agent there as it is. An assistant that Lumio 0.5.16 or earlier added stays under Lumio's control, wherever it is; a new key then gets a Gemini entry of its own, and the old entry stays as it is until you delete it.

### Added

- A **Flip screen 180°** switch turns the panel to the other landscape, for a panel mounted upside down. It needs Lumio Panel 0.5.6 and a ROM with the flip, which are not released yet; until then the switch does not appear.
- After the very first pairing, one notification links to the dashboard page.

### Fixed

- An update older than the installed version is no longer offered or installable, and a ROM channel that is not open yet offers nothing even if a file is already online.
- Home Assistant downloads ROMs only for the panel models you have paired, checks the free disk space first, continues an interrupted download, and no longer gives up on a slow connection after 10 minutes. An unchanged release is not downloaded again after a restart.
- An update no longer stays on "installing" for 10 minutes when the panel was busy, already had that version, or failed again with the same error: Home Assistant says so within a minute.
- A wrong or unreachable new Google AI Studio key no longer replaces the one that works, and a connection problem is no longer reported as a wrong key.
- Installing a ROM waits up to 60 minutes for the panel instead of 10, so a normal ROM update no longer ends with a timeout message.

### Added

- Preparation for **device registration** (Lumio Fleet): Home Assistant can pass a panel's signed request to the Lumio server when the panel has no internet of its own. **Nothing uses this yet:** no panel calls it, the server is not open to customers, and no data has been sent. It will start only with a later Lumio version, and only if you agree on the panel.

### Changed

- The [privacy policy](docs/PRIVACY.md) has a new section about device registration, which will be asked separately from analytics. What analytics and feedback collect has not changed.

## [0.5.16] - 2026-12-22

### Changed

- Lumio Core is now updated only together with the ROM, which keeps its rescue role when the panel starts. The **Lumio Core** update entity shows the installed version and no longer offers an install; ROM updates bring the new Core.

## [0.5.15] - 2026-12-22

### Fixed

- The help text of the action `add_wallpaper_image` passes Home Assistant's own integration check again. Nothing else changed since 0.5.14.

## [0.5.14] - 2026-12-22

### Fixed

- Opening the Lumio dashboard no longer shows Home Assistant's raw message "Error loading the dashboard strategy". This happened in a browser tab that was already open when Lumio Panel was installed or updated. Lumio now loads its own part first, and if something still cannot load it shows a Lumio message that says what to do.
- A Lumio file that was missing for a moment is no longer remembered as missing by the browser for a month.
- V1s panels ignore every ROM release made for the Sunmi P1, including trial releases with an unusual tag.

### Improved

- The **Lumio** entry in the sidebar opens the dashboard in any tab, without reloading the page first. A dashboard you edited yourself is left as it is.

### Added

- **Fine grid layout** (needs Lumio Panel 0.5.6 or later): the layout card can switch a page to a 12- or 24-column grid, where you drag tiles to any place and size, and set each tile's name, icon, text size, decimals, chart and colour. `lumio_panel.set_layout` accepts layout version 3 and returns the settings the panel ignored. Panels with an older app keep the current layout editor.
- **Home screen wallpaper from Home Assistant** (needs Lumio Panel 0.5.6 or later): choose the default background, a colour, a photo or an album, with blur and dim, using entities or the actions `set_wallpaper`, `add_wallpaper_image` and `remove_wallpaper_image`.
- Two switches (needs Lumio Panel 0.5.6 or later) show or hide the **microphone button** and the **motion sensor status** on the panel's side bar.

## [0.5.13] - 2026-12-11

### Added

- Remote ROM updates now know about the **Sunmi P1 (4G)**: new ROM channels `rom-e1` (P1 Ver 1) and `rom-h1` (P1 Ver 2) follow the GitHub release tags `v<version>-p1-e1` and `v<version>-p1-h1`. A P1 panel is only offered P1 ROMs, and a V1s panel (`rom-j2`, `rom-j3`) ignores every P1 release. Until a release carries a signed ROM manifest for a channel, the update screen shows "no update" for it, as before.

## [0.5.12] - 2026-12-05

### Changed

- A voice command without a place, such as "tắt hết đèn", now applies to the room the panel is in: Lumio tells Home Assistant which panel heard it. A panel that has no room in Home Assistant leaves such commands to the assistant, as before. Give each panel a room in **Settings › Devices & services › Lumio Panel**.
- The **Fast** voice of the Lumio assistant now uses a local Piper voice when your Home Assistant has one (the Piper add-on or a `wyoming-piper` container) with a voice for the assistant's language. Piper runs on your own server; with wyoming-piper 2.0.0 or newer it starts speaking the first sentence while the rest of the answer is still being written. Without Piper, Fast keeps using Google Translate as before. Save the voice settings once after installing Piper so the Lumio pipeline picks it up.

### Added

- An optional **Google Cloud speech-to-text** switch in the advanced voice settings. It appears only when the Google Cloud integration is set up, and it is off by default. When on, the panel's speech is recognized by Google Cloud (set the `latest_short` model in that integration's options), which is usually faster for short commands; when off, or if that integration is removed later, Gemini speech-to-text is used as before.

## [0.5.11] - 2026-12-05

### Changed

- More Vietnamese voice commands are answered by Home Assistant itself, without the AI assistant, so they run faster: setting light brightness, fan speed and curtain position in percent ("chỉnh đèn phòng khách lên 50%"), turning every light in a room on or off ("tắt hết đèn phòng khách"), or in the whole house when you say so ("tắt hết đèn trong nhà"), a socket or switch by its name ("bật ổ cắm tivi"), and asking a room's temperature ("nhiệt độ phòng khách bao nhiêu"). Open questions still go to the assistant. Questions about whether something is on still go to the assistant when it may control your devices; this is how Home Assistant works.
- The Vietnamese sentence file updates itself on the first start after the update if you have not edited it. If the new commands are not recognized yet, restart Home Assistant once more.

### Fixed

- Lumio's Vietnamese sentences for curtains by room ("mở rèm phòng khách") now move only curtains and blinds, never a roller door, garage door or gate in that room. Sockets and switches are never switched by room, only by name. A command without a place, such as "tắt hết đèn", is no longer caught by Lumio's sentences and is handled as before; only "cả nhà" or "trong nhà" turns every light in the house on or off locally. "Tăng", "giảm" or "hạ" with a percentage is handled locally only with a clear word such as "lên", "xuống" or "tới".
- Curtains by room run locally only when the curtain entity has the device class curtain, blind or shade; one without a device class now goes to the assistant instead. To keep it local, set the device class of that curtain entity in Home Assistant.

## [0.5.10] - 2026-12-05

### Fixed

- The Lumio room card and the Lumio dashboard no longer stop with an error when they are first drawn with incomplete data from Home Assistant, which can happen when another card passes its own data along. They now draw normally and fill in as soon as the entity list arrives.

## [0.5.9] - 2026-12-05

### Changed

- The system (ROM) update of a panel now follows the board inside that panel. The panel tells Home Assistant which board it has, V1s Ver 1 or V1s Ver 2, and Home Assistant offers only the system image built for that board. A system image for the other board is never offered or served.
- A panel that does not report its board shows its system update entity as unavailable, and the `lumio_panel.install_rom` action answers with a clear error instead of guessing. Panels on Lumio Panel app 0.5.0 or older do not report the board; update the app to 0.5.1 to get the entity back.

No system update is published through Home Assistant yet, so nothing changes on your panels today.

## [0.5.8] - 2026-12-05

### Changed

- The Lumio dashboard and the room card do less work each time a device changes state. They used to look through every entity of the house on each change; now they keep the short list of Lumio entities and rebuild it only when Home Assistant adds, removes or renames an entity. On a house with 2000 entities one update of the room card takes 0.4-0.8 ms instead of 1.3-2.1 ms, and the panel card about 0.05 ms instead of 0.3-0.6 ms. Nothing you see changes.

## [0.5.7] - 2026-12-04

### Added

- Lumio dashboard, Administration: a line shows the installed Lumio Panel version and whether a newer one is available. **Update now** installs it after you confirm, then reminds you to restart Home Assistant (it does not restart by itself). A link opens the blueprints page for the automatic update blueprint. Only administrators see this block. When Lumio Panel was installed from a ZIP file there is no update information, so the block explains how to install from the Marketplace instead. A release you chose to skip is shown as skipped and can still be installed.

## [0.5.6] - 2026-12-04

### Fixed

- Automatic update blueprint: the "updated" notice is no longer lost when Home Assistant restarts after the install. After the restart you get one notice naming the installed version.
- Automatic update blueprint: running the automation by hand when no new release is available no longer restarts Home Assistant. It only says that there is no new version.
- Blueprints and Assist sentences that ship with Lumio Panel now update themselves on systems that already had them. A file you have not edited is replaced by the new version and automations are reloaded; a file you edited is kept, with one warning in the log.

## [0.5.5] - 2026-12-04

### Fixed

- In the screensaver preview the Bold clock face now has the size the panel uses: it shrinks to fit its column in the split and overlay layouts (196 px and 174 px on a 1280 px screen) and keeps the full 324 px in the stacked and centred layouts. Before, the preview showed it larger than the panel does.

## [0.5.4] - 2026-12-04

### Fixed

- With a wide font (for example Be Vietnam Pro Light) the large clock tile could still overlap its weather column on room cards 548–600 px wide. The weather now moves below the time whenever the tile is narrower than 600 px (was 480 px).

## [0.5.3] - 2026-12-04

### Fixed

- On a phone-width room card the large clock tile no longer overlaps its weather column: the time scales with the tile, and on a narrow tile the weather moves to a line below. The wide climate tile wraps its mode buttons instead of overflowing.
- On a light Home Assistant theme the state text and icons of tiles that are on (climate, lock, media, scenes) are readable.
- The screensaver and Home previews are closer to the panel: indoor and activity lines use real values, the air-quality line shows its band and colour, the sun arc fills the part of the day that has passed, clock sizes and the left bar match, and a light that is on reads "On" the way the panel does.

### Changed

- The automatic update blueprint also skips a run when any entity of the Backup integration reports a backup or restore in progress, and its description says what happens without the Backup integration.

## [0.5.2] - 2026-12-04

### Added

- An **Automatic update** blueprint: at the hour you choose (03:00 by default) it installs a new Lumio Panel version from the Marketplace, sends a notification with the old and new version, and can restart Home Assistant. It skips the run while a backup or another update is in progress, and only notifies when the install fails. You turn it on by creating an automation from the blueprint.
- A README section on updates: Home Assistant shows new versions under **Settings → Updates** when Lumio Panel was installed from the Marketplace; a ZIP install has no update notice.
- Lumio screens for the dashboard's empty and error states: no panel paired yet (three steps and an **Add panel** button for administrators), panel not ready, panel offline (with the time it was last seen), loading, a room with no devices, and a section that cannot be shown (with a short code).
- A per-user switch **Lumio look for the Lumio dashboard** under Appearance. When it is off, the Lumio dashboard follows your Home Assistant theme.

### Changed

- The Lumio theme is applied only to the views of the Lumio dashboard. Other dashboards and the default theme are left as they are.
- The screensaver preview and the Home layout preview follow the panel's own layout rules (four screensaver layouts, five clock faces, the Home grid filled column by column), and the air-quality line is hidden when Home Assistant has no air-quality reading.

### Fixed

- Dark text on a dark background on the Lumio dashboard when an older light theme named "Lumio" was installed.
- Room cards keep readable text and icons on a light Home Assistant theme, and the large clock tile shows its weather column.
- **Add from link** in the install steps now shows the full GitHub address.

## [0.5.1] - 2026-12-04

### Fixed

- The description of the `config` field of `set_screensaver` no longer contains braces that the Home Assistant validator (hassfest) read as a placeholder.

## [0.5.0] - 2026-12-04

### Added

- Screensaver clock styles for panels that support them (Lumio app with the `saver_clock` capability): the `screensaver_clock` configuration select with Digital, Analog, Solar arc, Lunar calendar and Bold, and the `clock_style` field of the `set_screensaver` action. Older panels do not get the select, and the action answers `unsupported` instead of sending the style.
- Names in English and Vietnamese for the 13 ROM screensaver scenes in the screensaver theme select. A scene this version does not know shows its id.
- The panel card's **Screensaver** section picks the scene from a grid of small previews and the clock style from a row of five faces; both are saved together with the other screensaver changes.
- Clear messages when the panel refuses a ROM update: an older ROM than the one installed (`ROM_DOWNGRADE`), or a ROM version it cannot read or compare (`ROM_VERSION_UNKNOWN`). The ROM update entity shows them in its last result.

### Changed

- The `config` field of `set_screensaver` is now optional, so an automation can change only the clock style.
- New installs get the supply voltage and the per-zone temperature sensors disabled by default; they changed often and filled the recorder. Existing entities keep their setting. The overheat binary sensor and event stay on.
- A firmware channel with no published manifest yet is logged once at info level instead of a warning every six hours. The ROM channel, which this release does not publish on purpose, stays silent.
- The ROM update entity offers a ROM only when the panel reports its Lumio ROM version as `x.y.z` (or `x.y.z-dev`) and the release is newer. A stock ROM, an older panel that reports its build name, or a missing version shows as unknown instead of offering an update the panel would refuse.

## [0.4.0] - 2026-12-03

### Added

- Theme colour for panels that support it (Lumio app with the `accent` capability): 16 base colours plus hue shift and lightness, set on the panel or from Home Assistant over Lumio Link. Three configuration entities: the `accent` select (Theme colour) and the `accent_shade` (Hue shift) and `accent_tone` (Lightness) numbers. The panel keeps colours readable and apart from device colours, so a number can settle on a slightly different value than the one you set. Older panels do not get these entities and keep the default amber.
- The Lumio room card follows the panel's theme colour, including the switch toggles. Without a supporting panel it stays amber.
- Customizable screensaver for panels that support it: a **Screensaver** section in the Lumio panel card (live preview, five presets, scene/colour/photo backgrounds, a photo library with upload and a Media browser, blocks by area, sensors, day and night look), the `screensaver_preset` and `screensaver_background` selects, the `screensaver_photo_interval` number, the actions `set_screensaver`, `add_screensaver_image` and `remove_screensaver_image`, the device action **Set screensaver preset** and the blueprint `screensaver_context.yaml`.

### Changed

- When a panel moves to the customizable screensaver, the old `flat` screensaver theme becomes the Classic preset with the dimmed night look; other themes become the Glass & metal preset with that scene.
- The default Glass & metal preset leaves the air quality (AQI) block off. Turn it on in **Screensaver → Blocks**.

### Fixed

- Flaky integration tests (reconnect loop and simulator timing) now pass reliably.

## [0.3.11] - 2026-12-02

### Fixed

- The integration package imports again without Home Assistant for the standalone protocol tools (an import added in 0.3.9 ran too early).
- `hacs.json` drops `render_readme`, which HACS no longer documents.

## [0.3.10] - 2026-12-02

### Fixed

- The Vietnamese Assist sentences (`custom_sentences/vi/lumio_panel.yaml`) now ship in the release ZIP. On setup the integration copies them to `/config/custom_sentences/vi/` when the file is missing, without overwriting a copy you edited. Restart Home Assistant once so Assist loads them.

## [0.3.9] - 2026-12-02

### Added

- "Revoke panel access" button on each panel device. It cuts the panel's Home Assistant access at once (even when the panel is offline), tells an online panel to show its pairing screen, and keeps the entry waiting for a new pairing code.

### Changed

- Each panel's Home Assistant user is named after its room ("Lumio Panel <name> · <room>"). Existing panels are renamed on their next connection and keep their user and token.

## [0.3.8] - 2026-12-02

### Added

- Two switches on each panel device: "Show settings on the panel" and "Allow layout editing". Both are on by default and appear only when the panel supports them.
- `lumio_panel.set_edit_visible` action, with the Link command `edit_visible`. An older panel answers `unsupported` and its entry keeps working.

## [0.3.7] - 2026-12-01

### Fixed

- The anonymising filter writes its MAC address rule the same way as the Lumio app (`[-:]`), so both stay safe on Android 6 and keep matching the shared test vectors.

## [0.3.6] - 2026-12-01

### Fixed

- A panel's "offline" repair now clears itself as soon as the panel connects again, including after a firmware flash.

### Changed

- Voice: the suggested Lumio pipeline is now Google AI speech-to-text with local Piper text-to-speech. Measured on a Home Assistant VM, PhoWhisper (transformers) ran out of memory or hung, so Lumio no longer suggests it; local speech-to-text is suggested only as faster-whisper `small-int8` on a strong CPU. The speech repair counts any speech-to-text engine, cloud included, and stays away once local text-to-speech is installed.

## [0.3.5] - 2026-12-01

### Fixed

- `lumio_panel.speak` works on panels without free-text speech: Home Assistant now renders the message with its default text-to-speech engine (for example Piper) in the chosen language and plays it on the panel speaker as an announcement. Without an engine the action reports that no TTS engine is available.
- Panels that send an empty side rail with the default `home` main board no longer have their layout rejected.
- The kiosk lock works on panels that advertise the `kiosk` capability (new Lumio app builds).

## [0.3.4] - 2026-12-01

Vietnamese notes: [CHANGELOG.vi.md](CHANGELOG.vi.md).

### Fixed

- Local Vietnamese speech guide: PhoWhisper is a transformers model, so the Whisper add-on needs `model: custom`, `custom_model_type: transformers` and `language: vi`. The repair, the voice assistant options and `docs/voice-local.md` now say so; the earlier "faster-whisper int8" hint was wrong.
- The local speech repair now clears (or returns) as soon as a speech-to-text or text-to-speech engine is added or removed, without reloading the integration.

## [0.3.3] - 2026-12-01

Vietnamese notes: [CHANGELOG.vi.md](CHANGELOG.vi.md).

### Added

- Two separate privacy choices per panel: **Send periodic usage stats** (the former analytics switch, renamed) and the new **Send each crash report** switch, shown for panels that report the crash choice. Turning one off deletes only its own data. Older panels keep working; their crash reports follow the usage choice as before.
- Local Vietnamese speech suggestion: the voice assistant options and a repair suggest faster-whisper with PhoWhisper (`base` int8 on ARM or small hosts, `small` int8 on x86) and the Piper voice `vi_VN-vais1000-medium`, both through Wyoming. Only local engines are suggested. Guide with licenses: `docs/voice-local.md` (Piper is GPL-3.0 and runs as its own service).
- **Electricity cost (EVN)** options: pick an energy sensor; Lumio sends panels that support it the last 24 hours and 30 days of use and this month's cost with the EVN residential tiers (QĐ 1279/QĐ-BCT, editable, VAT configurable). New Link command `energy_summary` (contract C-015); the panel chart follows in a later app release.
- Simple (guest) mode: a *Simple mode* switch and the `lumio_panel.set_simple_mode` action (with 4–6 tiles) for panels that support it (contract C-012). The panel does not report the mode back, so the switch keeps what Home Assistant last sent.

- *Power source* (battery, mains with a battery adapter, no battery) and *Supply voltage* diagnostic sensors for panels that report them (contract C-013). The battery sensor is unavailable when the panel does not run on a real battery.

### Changed

- Privacy: the author's private repository now keeps problem reports and feedback for 90 days and raw daily totals for 30 days (was 180 days).

### Fixed

- Panels on mains with a battery adapter or without a battery can install ROM updates; the 30 % battery rule only applies to a real battery.
- Saving the firmware source options no longer drops other integration options.
- Documentation examples use documentation IP addresses (192.0.2.x) and no longer link to internal notes.

## [0.3.2] - 2026-12-01

Vietnamese notes: [CHANGELOG.vi.md](CHANGELOG.vi.md).

### Added

- Repair when a panel runs a Lumio app too old for controls (Lumio Link v1 only). It clears itself once the updated panel reconnects.
- Repair when GitHub rejects the token for the private firmware repository. It clears after a successful check with a new token.
- Reference documentation in English and Vietnamese (`docs/reference.md`): supported devices and functions, installation and configuration parameters, data updates, use cases, examples, known limitations and troubleshooting.
- The Lumio dashboard shows a small author credit with a link to the author's site.

### Changed

- The integration code is fully type-annotated and checked with `mypy --strict`. Every module has more than 95 % test coverage.
- Quality scale: documentation, strict typing and test coverage rules are now done.

## [0.3.1] - 2026-12-01

Vietnamese notes: [CHANGELOG.vi.md](CHANGELOG.vi.md).

### Added

- Privacy-first analytics (PLAN-048): panels that agree on screen share daily anonymous totals. A *Share anonymous analytics* switch per panel can turn it off (and back on only for a policy already accepted on the panel). Nothing is pulled or sent without that consent.
- Feedback: a repair offers to send a problem report when a panel crashes, rolls back an update or stays offline for 30 minutes. The Lumio dashboard has a Feedback tab, and the new `send_feedback` and `delete_analytics_data` actions are available.
- A notification asks for feedback once, three days after each integration update.
- Reports that cannot be sent wait in an outbox (30 days, 5 MB) and can be downloaded from the Feedback tab.
- Privacy policy in English and Vietnamese (`docs/PRIVACY.md`).

### Security

- Personal data (IP, MAC, Wi-Fi names, URLs, tokens, phone numbers, emails, paths, entity IDs) is removed from text and logs before storage or sending. Diagnostics show only consent and counts.

## [0.3.0] - 2026-12-01

Vietnamese notes: [CHANGELOG.vi.md](CHANGELOG.vi.md).

### Added

- Panel camera: `camera.<panel>` snapshots, a camera switch, a mode select (off, motion, stream) and a frame-rate number. The `show_camera` action opens a camera on chosen panels.
- Alarm: `alarm_disarm` accepts the Lumio PIN or the Home Assistant alarm code. The bundled "alarm triggered" blueprint sends a critical alert, turns screens on and speaks on every panel.
- Voice assistant: options steps for the Lumio assistant (name, rules, fast or natural voice, follow-up conversation, wake word through a Home Assistant engine), the `configure_voice` and `end_voice_session` actions, and offline voice packs delivered to Lumio Core. You install the wake word engine on your own Home Assistant; Lumio does not include one, nor a wake word model.
- Automations: device triggers for card tapped, scene activated, unlock held, page changed, presence and screensaver; device actions and conditions; `send_notification` with priority and tag; `backup_config` and `restore_config`. Four blueprints are copied to your blueprints folder on setup.
- New `event.<panel>_panel_touch` entity on panels that report touches, for automations built in the UI.
- System health page (Settings › System › Repairs › System information) shows the version, author, license and connected panels.
- Diagnostics include an About block with author and license.
- Update entities report the last result (installed, rolled back, rescue, error). A voice-pack channel is added.
- Reconfigure flow. Re-pairing a reflashed panel keeps the existing entry and entity IDs.

### Changed

- The panel PIN accepts 4 to 8 digits.
- Dashboard card v4 follows the panel layout v2 (pages, rail) with history, forecast and lunar date. A red **Reload** banner appears when the panel layout changed elsewhere.
- Setup and options steps show numbered steps and field descriptions in Vietnamese and English.
- Setup errors (panel unreachable, credentials changed, no local Home Assistant URL) are translated.
- The device page lists the manufacturer as "Lumio · Felix Nguyễn" and links to the author's site.

### Fixed

- A malformed panel state no longer drops the Link connection. The integration reconnects after unexpected errors.

### Attribution

- Lumio Panel is created by Felix Nguyễn (Nguyễn Tiến Thành). NOTICE, README and every source file carry the author, and release ZIPs now include LICENSE and NOTICE.

## [0.2.0] - 2026-11-23

### Added

- Automatic Lumio dashboard at `/lumio` with a bundled card and theme. Integration options can hide or recreate the original dashboard while preserving user edits.
- On compatible panels, control theme, layout, screensaver, brightness, volume and sound effects. Admins can manage Wi-Fi, Settings visibility, kiosk mode and PINs.
- Pair with the QR code shown on supported panels or enter the six-digit code.

### Changed

- Wi-Fi changes require confirmation on the panel. The panel restores its previous network if it cannot reconnect after switching.

## [0.1.0]

### Added

- Home Assistant Marketplace installation for Core 2026.11.0 or later, with a release ZIP for manual installation.
- Local panel discovery and six-digit WSS pairing through Lumio Link v1, with signed WS support for panels with a pre-provisioned key.
- Backlight control, screen and battery readings, motion detection, wake and restart buttons, and panel notifications.
- Lumio app and Core update entities, with stable and beta firmware channels, a public mirror, and optional read-only access to the private firmware repository.
- English and Vietnamese setup guides and a Python simulator for testing pairing, controls and update progress.

[Unreleased]: https://github.com/Felix-Nguyen05/lumio-ha/compare/v0.5.12...HEAD
[0.5.12]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.12
[0.5.11]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.11
[0.5.10]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.10
[0.5.9]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.9
[0.5.8]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.8
[0.5.7]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.7
[0.5.6]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.6
[0.5.5]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.5
[0.5.4]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.4
[0.5.3]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.3
[0.5.2]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.2
[0.5.1]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.1
[0.5.0]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.0
[0.4.0]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.4.0
[0.3.11]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.11
[0.3.10]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.10
[0.3.9]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.9
[0.3.8]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.8
[0.3.7]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.7
[0.3.6]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.6
[0.3.5]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.5
[0.3.4]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.4
[0.3.3]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.3
[0.3.2]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.2
[0.3.1]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.1
[0.3.0]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.0
[0.2.0]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.2.0
[0.1.0]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.1.0
