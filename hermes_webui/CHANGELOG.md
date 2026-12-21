# Changelog

All notable changes to the Hermes Agent (WebUI) Home Assistant app are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions match `version` in `config.yaml`.

This app is a fork of [WolframRavenwolf/hermes-ha-addon](https://github.com/WolframRavenwolf/hermes-ha-addon) at `v1.3.10`, with a different architecture. For earlier versions, see the changelog in that repository.

## [0.2.0] - 2026-12-17

The agent and the WebUI move to a new tested pair.

### Before you update

- **There is no way back to 0.1.x without a backup.** Hermes moves its database (`state.db`) to a newer format at the first start, which older versions can't read. Create a full Home Assistant backup first. To go back, restore that backup.
- **Home Assistant doesn't install this version by itself,** even with automatic updates on. Start the update on the app's page.
- **WeCom, QQ Bot, Weixin and Yuanbao stop after the update** if you use one of them, and so do the ByteRover and RetainDB memory providers. Hermes moved them into plugins, and the app doesn't download code by itself, so the log says which plugin is missing. `hermes plugins install <name>` in the terminal installs it, for example `hermes plugins install wecom`. That plugin is then your own code; see "Your own plugins" in the documentation, also for what a restore keeps. Not tested in this app.
- **SMS through Twilio is off from this version.** Its adapter needs an inbound webhook even to send messages, which can't reach the app, and sending had never been tested here. Incoming A2A calls and BlueBubbles, which never worked in this app, are off as well.
- At the first start after the update, the log shows one error about `no such table: resumable_subagents`, with two tracebacks. The WebUI looks for interrupted background tasks a moment before Hermes has updated the database, and tries again later. It appears only once, and nothing is lost.

### Component versions

| Component | Version |
|---|---|
| hermes-agent | `v0.23.6` (official image, pinned by digest; was `v0.22.7`) |
| hermes-webui | `v0.52.786` (was `v0.52.544`) |
| `homeassistant` plugin | 2.0.5 (commit `a2cd37a`, newer than the commit that the plugin catalog of agent v0.23.6 names; was 2.0.1 at `6313fad`) |
| `claude-subscription-directsdk` plugin | 0.5.2 (commit `53b5b5b`; was 0.3.5) |
| Claude Code CLI | 2.1.332 (npm `stable`; was 2.1.325) |

Hermes Agent v1.0 came out on 2026-12-08, with two follow-up releases in its first three days. This release stays on the last 0.23 version, and v1.0 comes with a later release.

The Claude plugin's marketplace page now names 0.5.5, released on 2026-12-13. Its changes since 0.5.2 bring no security fix: they improve several logins at once, reword messages, and pass a plan-limit refusal on to a fallback provider if you set one up. This release keeps 0.5.2, which passed the tests below, and 0.5.5 comes with a later release.

### Changed

- **Hermes Agent v0.23** lets one gateway own each conversation, moves six messengers (DingTalk, Feishu/Lark, QQ Bot, WeCom, Weixin, Yuanbao) and the Google Meet and Teams meeting tools into plugins, and moves the ByteRover and RetainDB memory providers out of the core. For the details, see the agent's [release notes](https://github.com/NousResearch/hermes-agent/releases).
- **One Home Assistant notification instead of many:** Hermes now keeps a single "Hermes Agent" notification and replaces it with each new message, so a failure notice of a scheduled task can be replaced by another task's output. "One notification at a time" in the documentation shows the setting for one notification per message, as before.
- **Claude subscription plugin 0.5.2:**
  - Telemetry and error reports of Claude Code are off by default now (`claude_code_telemetry`). The model list stays complete without them: with a Pro login and telemetry off, it showed all nine models (measured on a Raspberry Pi 5).
  - At most four Claude Code processes run at once (`max_concurrent`). The plugin's notes give about 250 MB per process.
  - The new setting `extra_usage` decides what happens once your account draws paid extra usage. Its default, `notify`, carries on and logs one warning per limit window.
  - Claude Code no longer reads files named with `@` in a message by itself, and credentials meant for other providers no longer reach it.
  - In the WebUI's model list the provider is now called **Claude Code (subscription)**. In `hermes model` it is **Claude Subscription DirectSDK, experimental**.
- **Claude Code 2.1.332** shows a shorter sign-in address on `claude.ai` during `claude auth login`. It is Anthropic's own sign-in page, as before.
- **`homeassistant` plugin 2.0.5:** `ha_call_service` reads the entity's state before it calls the service. A failing time-zone lookup backs off, and state-change events and notifications are more reliable.
- `hermes update` after the agent's new `--cpu-profile` option gets the app's message too.

### Security

- Agent v0.23.6 is outside the ranges of the Hermes Agent advisories GHSA-p22p-9ph6-gmrh (high, up to v0.23.1; it needs a Docker or SSH terminal backend with Bot Desktop, so this app's defaults weren't affected) and GHSA-rfch-f32v-386j (medium, up to v0.23.3; it needs `hermes serve` or `hermes dashboard`, which this app doesn't run).
- Agent v0.23.6 is inside the range of GHSA-jhq9-2fj9-wjvq (high, published 2026-12-16, fixed in v1.0.1 and not in 0.23): the git review routes of the Hermes dashboard let a request overwrite files. This app never starts the dashboard, the WebUI doesn't serve those routes, and Home Assistant's Ingress reaches only the WebUI, so they can't be reached. Don't start `hermes dashboard` or `hermes serve` by hand in the terminal.
- **Inbound listeners with agent v0.23:** a listen address written into `.env`, such as `A2A_HOST=0.0.0.0`, could win for a moment while the gateway started, and the running gateway now applies `.env` edits within about 30 seconds without the app's fixed values. Either way, that listener accepted connections on every address of the app's container. So the app now turns such a line into a comment at every start and writes its own value after it (the log names the setting, never its value), and it turns off incoming A2A calls, BlueBubbles and SMS, which can't work here anyway. Telegram's webhook server stays on 127.0.0.1 unless you set its address yourself. Before, the app only warned.
- The new agent image adds a service that starts one gateway per profile. The app removes it, because it runs one gateway of its own. The build now stops if a future agent image brings any service or start script the app doesn't know.

### Verified

All numbers are measured unless marked otherwise.

- **Real Raspberry Pi 5 (4 GB, NVMe SSD, Wi-Fi, Home Assistant OS 18.5, AppArmor on, Supervisor and Core 2026.12.2), 2026-12-13:** `pi-gate.sh` GREEN on the final code, 153 checks.
  - RAM: 175 MiB idle, 554 MiB after a chat with a test model (0.1.1: 467 MiB), 594 MiB with the gateway after scheduled tasks.
  - Real Ingress (74 checks), the logged-out Claude checks (52) and the scheduled-task checks with backup, restore and catch-up (27) all passed.
  - Cold backup: payload 8 KB fresh and 3.5 MB after setup, plus `image.tar` 1.31 GB. The container was down 66 s.
- **24 hours with the Claude subscription on that Pi, 2026-12-13 to 2026-12-14:** 120 of 120 scheduled tasks (Pro, Sonnet 5.5, one every 12 minutes) completed through the gateway, with no restart and no leftover Claude Code process. One Wi-Fi drop delayed one task by a minute, and Hermes recovered by itself. The gateway's memory grew by 95 MiB in four steps and stayed flat after the last task (0.1.1: 89 MiB). A chat in the WebUI worked alongside.
- **Real update from 0.1.1 on that Pi** (Core 2026.12.2), with 121 sessions and a Claude login, 2026-12-11: the update took 7 minutes. All sessions and messages, the login and the chosen model stayed. A Claude chat answered through real Ingress, and a scheduled task with Claude ran through the gateway.
- **amd64 (WSL testbed with a real Supervisor 2026.12.2 and Home Assistant 2026.11), 2026-12-17,** on the final code:
  - Unit tests 270 OK, harness smoke 221/0, Claude checks 95/0 and 52/0, real Ingress 75 checks passed.
  - Cold backup: payload 8 KB on a fresh install, plus `image.tar` 1.35 GB.
  - Scheduled tasks: 26 of 27 checks in the full run. The one failure notice of the test task that fails on purpose didn't reach Home Assistant within 4.5 minutes; the cause wasn't found. Two reruns, one under the same load, passed, as did the Raspberry Pi run above.
  - Uninstall and a fresh install: real Ingress again, 74 checks passed.
  - Watchdog: with the WebUI frozen, `/health` failed after 5 s, and the Supervisor restarted the app after 179 s.
  - Harness smoke without the capabilities that Supervisor 2026.12 drops on new installations (`NET_RAW`, `MKNOD`, `AUDIT_WRITE`, `SETFCAP`): 221/0.
- **Migration test from 0.1.1** with real chats, files, `.env` keys and a scheduled task: 25/0. The database moved from schema 32 to 34, and every session and message stayed.
- **Listen addresses:** with `A2A_HOST=0.0.0.0` and `SMS_WEBHOOK_HOST=0.0.0.0` in `.env`, 0 of 12 starts opened a listener on every address (before the fix: 4 of 5). Edits to `.env` and `config.yaml` that ask for such listeners while the gateway runs opened nothing within 75 seconds, while a Telegram token added in the same edit was applied.
- **Review:** an independent QA review of all 0.2.0 changes found one major issue (the listen addresses above) and smaller ones; two follow-up reviews of the fixes were GREEN.
- **Architectures built:** aarch64 (on the Pi) and amd64. `image.tar` is 1.31 GB (aarch64) and 1.35 GB (amd64).
- **Policy re-check** of the Anthropic pages and the Claude plugin, 2026-12-17: the pages are unchanged; the plugin's caller name and relay are unchanged up to 0.5.5.
- **Not tested:**
  - a real messenger connection
  - Email end to end
  - the plugins that left the agent's core (WeCom, QQ Bot, Weixin, Yuanbao, ByteRover, RetainDB)
  - scheduled tasks or chats over several days, and a reboot during a task
  - the update from 0.1.1 through the public store, which follows after publication
  - an 8 GB Pi with an SSD on this release

## [0.1.1] - 2026-11-21

A fix release. The agent and the WebUI stay at the tested pair.

### Component versions

| Component | Version |
|---|---|
| hermes-agent | `v0.22.7` (official image, pinned by digest, unchanged) |
| hermes-webui | `v0.52.544` (unchanged) |
| `homeassistant` plugin | 2.0.1 (commit `6313fad`, was `4d492b1`) |
| `claude-subscription-directsdk` plugin | 0.3.5 (commit `6313fad`, was 0.3.4 at `e7a218f`) |
| Claude Code CLI | 2.1.325 (was 2.1.316) |

The marketplace page of the Claude plugin named 0.4.0 (`72eb3b8`) on 2026-11-20, a day after it appeared, and that plugin's own changelog still lists 0.4.0 as unreleased. This release keeps the tested 0.3.5. The move to 0.4.0, whose telemetry default changes, comes with a later release.

### Changed

- The Claude subscription plugin moves to 0.3.5 (commit `6313fad`, as its marketplace page names), which adds Fable 5.2 and makes it the `fable` alias, and lists Mythos 5.2 for verified organizations. The Claude Code CLI moves to 2.1.325, which Fable 5.2 needs (2.1.321 or newer) and which includes a security fix for compressed responses.
- New app icon: a winged sandal on a teal circle, drawn for this app. It replaces the gold robot taken over from Wolfram's fork.
- `ha_get_state` also returns the times in Home Assistant's local time zone (`last_changed_local` and similar). To learn the zone, the plugin reads Home Assistant's `/api/config` about once an hour (same plugin move).
- DOCS and the README give the measured times for a Raspberry Pi 5 with a microSD card: about 22 minutes for the first install and 3 to 5½ minutes of downtime per backup, against about 5 minutes and about a minute on an SSD.

### Added

- An app logo (`logo.png`) for the app's detail page.

### Fixed

- The WebUI's "Check now" button and the update channel switch no longer contact GitHub or show an update banner. The update check answers "disabled" for every request.
- `hermes update` after an option with a value, such as `hermes -p work update` or the abbreviated `hermes --mod x update`, now gets the app's message instead of the base image's `docker pull` advice. `hermes -z update`, a one-word prompt, is no longer refused.
- Starting, stopping or restarting the gateway from the WebUI now explains that the app manages the gateway, instead of saying the app runs without one.
- Home Assistant actions with extra settings, such as "turn the light on at 30 %", now work on the first try: the settings are no longer refused when the model passes them as an object. The built-in `homeassistant` plugin moves to commit `6313fad` (still version 2.0.1, the same commit as the Claude plugin). Before, the first such call was refused, and only a model that retried with a text form got through. Seen, and confirmed fixed, on a real Raspberry Pi 5.
- A device that confirms a switch a moment after Home Assistant answers is no longer reported as "already in that state". The Home Assistant tools now re-check the state for up to 1.5 s, and report an error if the device never reaches the requested state (same plugin move).
- The Claude setup in DOCS and the README now says to start a new chat after choosing the model. A chat opened earlier keeps the WebUI's default model `openai/gpt-5.4-mini` and fails with `Model not found`; DOCS also lists this message under Claude troubleshooting.

### Security

- The Home Assistant tools refuse domain, service and entity names with a trailing line break, such as `shell_command` followed by one. Such a name could slip past the plugin's list of blocked domains (for example `shell_command`, `python_script` or `hassio`) and its entity allow and deny lists. Part of the `homeassistant` plugin move to `6313fad`.
- A blocked script can no longer run when the same call also names an allowed entity. The plugin now checks every target of a call against its entity policy (same plugin move).
- Requests whose path holds raw bytes outside printable ASCII are refused with 400. Some of these bytes let a request from inside the system slip past the app's blocked paths; through Home Assistant's Ingress they were already refused.

### Verified

All numbers are measured unless marked otherwise.

- **Real Raspberry Pi 5 (4 GB, Home Assistant OS 18.5, AppArmor on, microSD card, Wi-Fi), 2026-11-20:** `pi-gate.sh` GREEN on the final build.
  - Build on the device: 1,351 s for the first install, 1,042 s for a rebuild. The SD card is the limit; on the SSD of 0.1.0 it was 310 s.
  - RAM: 177 MiB idle, 463 MiB after a chat, 585 MiB with the gateway after scheduled tasks.
  - Real Ingress, the logged-out Claude checks, and the scheduled-task checks including restore and catch-up all passed.
  - Cold backup: payload 8 KB fresh and 3.6 MB after setup, plus `image.tar` 1.29 GB. The container was down 196 s and 322 s in two runs on the SD card.
- **By hand on that Pi:**
  - A real chat with the Claude subscription (Pro, Sonnet 5.5, CLI 2.1.325, plugin 0.3.5) answered through the Home Assistant tools.
  - "Turn the WLED light on at 30 %, then off" succeeded on the first call with the new `homeassistant` plugin. With the old one, the first call was refused.
- **amd64 (WSL testbed with a real Supervisor), 2026-11-20:** `gate.sh` GREEN.
  - Unit tests 242 OK, harness smoke 217/0, Claude smoke 95/0.
  - Install, refused options, real Ingress, cold backup (payload 8 KB), Claude checks and scheduled tasks all passed.
- **Update from 0.1.0:**
  - In the testbed, through the real Supervisor: 70 s, settings and files kept.
  - Migration test with real chats, files, `.env` keys and a scheduled task: 25/0. No schema change.
- **Review:** an independent QA review of all 0.1.1 changes was GREEN; its findings are fixed.
- **Architectures built:** aarch64 (on the Pi) and amd64. `image.tar` is 1.29 GB (aarch64) and 1.30 GB (amd64).
- **Policy re-check** of the Anthropic pages and the Claude plugin, 2026-11-20: unchanged.
- **Not tested:**
  - a real messenger connection
  - Email and SMS end to end
  - scheduled agent tasks with the Claude subscription (plugin issue #47)
  - the update from 0.1.0 through the public store, which follows after publication
  - an 8 GB Pi with an SSD on this release

## [0.1.0] - 2026-11-12

First version of this fork.

### Component versions

| Component | Version |
|---|---|
| hermes-agent | `v0.22.7` (official image, pinned by digest) |
| hermes-webui | `v0.52.544` |
| `homeassistant` plugin | 2.0.1 (commit `4d492b1`) |
| `claude-subscription-directsdk` plugin | 0.3.4 (commit `e7a218f`) |
| Claude Code CLI | 2.1.316 |

### Added

- hermes-webui as the user interface, through Home Assistant Ingress.
- All code in an immutable image. Nothing is downloaded or installed at container start.
- Home Assistant tools through the Supervisor token, with an optional long-lived token.
- An optional web terminal, off by default.
- An optional Claude subscription provider, off by default.
- Cold backups that hold user data only.
- The Hermes gateway as a permanent service, so scheduled tasks fire by themselves, and missed runs are caught up once after a stop.
- Failed scheduled tasks can be reported as Home Assistant notifications.
- Messengers that connect outward (for example Telegram, Discord, Slack, Matrix), set up in the terminal. None is configured by default, and unknown senders get no answer.

### Changed

- The app folder and slug are now `hermes_webui`.
- Updates arrive only as new app versions. The built-in update paths of Hermes, hermes-webui and Claude Code are closed.

### Removed

- The runtime git install and `auto_update`.
- Multi-profile support, and the original's own gateway launcher, supervisor and logger, as well as the dashboard and Desktop launchers. The gateway itself now runs as an s6 service.
- The API server, inbound webhooks, `access_password`, direct ports, the self-signed CA and htpasswd.
- The landing page, Homebrew, Go, gh, tmux terminals and dotfiles in `/config`.
- The `/share` and `/media` mappings.

### Verified

All numbers are measured unless marked otherwise.

- **Real Raspberry Pi 5 (8 GB, Home Assistant OS 18.4, AppArmor on), test SSD, 2026-11-11 and 2026-11-12:** `pi-gate.sh` GREEN twice.
  - Build on the device 310 s the first time, 9 to 45 s for a rebuild. RAM 166 MiB idle, 464 MiB after a chat, 560 MiB with the gateway after scheduled tasks.
  - Real Ingress, the logged-out Claude checks and the scheduled-task checks all passed: tasks fire every minute, a failing task makes one Home Assistant notification, missed runs are caught up once after a stop and after a restore, and only the Ingress port listens.
  - Cold backup: container down 56 s; payload 8 KB fresh and 3.6 MB after setup (the rest is Hermes' bundled skills), plus `image.tar` 1.27 GB.
  - A real chat with the Claude subscription (Pro, Sonnet 5.5) used the Home Assistant tools.
- **amd64 (WSL testbed with a real Supervisor), 2026-11-12:** `gate.sh` GREEN (unit tests, both smoke tests, install, refused options, real Ingress, cold backup, scheduled tasks), and the watchdog replaced a frozen WebUI after 194 s; restore and reinstall checked earlier; image 1.28 GB compressed, 3.6 GB unpacked.
- **Not tested:** a real messenger connection; Email and SMS end to end; scheduled agent tasks with the Claude subscription (plugin issue #47); the update from a previous version (not applicable to 0.1.0).
