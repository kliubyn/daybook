---
name: daybook
description: Install, update or extend Daybook, a calm Mac dashboard for your workday (today's tasks, hours at the Mac and in Claude Code, start times, streaks, savings, and optionally email, calendar, income and site stats). Use when someone says "install Daybook", "update Daybook", "set up the Daybook email check", or asks for a morning dashboard or start-of-day app.
---

# Daybook

Version 1.1.0. Mac only.

Daybook is one page that Claude publishes for the person and that they install as a Mac app from the Claude desktop app. It greets them, shows what is waiting on them today, how long they have been at it, and the few numbers they care about. Everything it keeps stays on their Mac:
- `~/.config/daybook/` holds their settings (`config.json`) and what they type in (tasks, streaks, savings).
- `~/Library/Caches/daybook/` holds things it can read again. Safe to delete.

Talk to them in plain words, one question at a time. No jargon, no em dashes.

## Install

1. **Check the Mac.** Run `python3 --version`. If it fails, ask them to run `xcode-select --install` and come back. They need the Claude desktop app. Windows and Linux are not supported.
2. **Publish their own copy.** Each person needs their own copy, published from their own account: a copy someone else shares cannot read files on their Mac.
   - Read the artifacts `guide` (topic `pages`) once.
   - Publish `app/index.html` from this folder with `publish_files`: title `Daybook`, icon `checkbox`.
   - Declare the desktop capability: `declare_capabilities` with `{"desktop": {}}`.
3. **Install.** Give them the link and say: open it, choose **Install as app** from the artifact's menu, then open Daybook from the Dock. Tell them, in one line, that it will ask for full access because it reads Claude Code's chat logs (times and token counts only) and keeps its own files.
4. **First open.** The app asks their name and currency itself (dollars unless they pick another) and says what it reads. Nothing else is needed. Cards that need a connection stay hidden until it is set up.
5. **Offer the extras**, once, in one short list: the email check, the calendar, income, site stats. Set up only what they pick.

## Settings

`~/.config/daybook/config.json`, key `me`. The app writes `name`, `currency`, `locale` and `since` itself on first open. Add the rest only for parts they set up. Read the file first and change only `me` keys you mean to change.

```json
{
  "me": {
    "name": "Sam",
    "currency": "USD",
    "locale": "en-US",
    "email": "sam@example.com",
    "email_check": { "at": "07:30", "days": [1, 2, 3, 4, 5], "slack": false },
    "calendar": { "server": "Google Calendar", "tool": "list_events", "args": {} },
    "sites": ["example.com"],
    "form_sites": ["example.com"],
    "x": ["samdesigns"],
    "social": true
  }
}
```

- `days`: Monday is 1, Sunday is 7.
- `email`: the inbox their mail links open in (Gmail's account switcher).
- `sites`: their own websites, for the Growth tab. `form_sites`: sites whose form sends and bookings count as enquiries.
- `x`: their X handles, main one first. `social: true` shows the X and LinkedIn tile.
- Never put passwords, API keys or tokens in this file.

## Extras

### Email check
A scheduled task reads their inbox before their day starts and lists who is waiting on a reply in Today.
1. Ask: which time (default 7:30 on weekdays, their own time zone), which addresses are theirs, and whether clients write to them on Slack.
2. Ask before creating it: it is a standing job on their account. Then create a scheduled task from `tasks/email-check.md`, with the placeholders filled in, at that time on those days.
3. Write `me.email_check` and `me.email` so the app says when the check runs.
It is read only: it never sends, drafts, labels, archives or marks anything read.

### Calendar
For the Schedule card and the "Next" line under the greeting.
1. Find which calendar connector they have (Google Calendar, Notion Calendar) and the name of its tool that lists events. `describe_capabilities` for `mcp` shows what is available.
2. Declare it on their copy of the page: `declare_capabilities` with `{"desktop": {}, "mcp": {"servers": [{"server": "<name>", "tools": ["<tool>"]}]}}`.
3. Write `me.calendar` with `server` and `tool`. The app calls the tool with `timeMin`, `timeMax` and `timeZone`; put anything else the tool needs in `args`.
Notion Calendar: server `Notion`, tool `notion-calendar-list-events`.

### Income
The Year, Money in and Invoices cards read `~/Library/Caches/daybook/money.json`. Ask where their invoices live (an accounting app export, a folder of PDFs, a spreadsheet) and write a small script that produces it. Real figures never leave the Mac.

### Site stats
- Plausible: they export a zip from Plausible into `~/.config/daybook/plausible/`.
- PostHog: they paste a personal API key into the app (Growth tab). The app stores it in `~/.config/daybook/posthog-key`, readable only by them. Never ask for a key in the chat.
Add the sites to `me.sites`.

## Update

The app does not update itself. When they ask to update Daybook:
1. Get the newest skill first; the copy on their Mac may be old. Download it to a new temporary folder: `d=$(mktemp -d) && git clone --depth 1 https://github.com/kliubyn/daybook.git "$d/daybook" && echo "$d/daybook"`. Follow the Update steps in that copy's `skill/SKILL.md` from here on.
2. If the skill is installed in `~/.claude/skills/daybook`, copy the contents of the downloaded `skill` folder over it, so the next update starts from this version.
3. Find their copy of the app with `list_artifacts` (title `Daybook`). If there is none, this is an install, not an update.
4. If they changed the page themselves, say that updating replaces their changes, and ask before going on.
5. Republish the downloaded `skill/app/index.html` to it with `publish_files`, with its `slug` and its current version as `base_version`. Keep its title, icon and capabilities as they are: a calendar they connected stays connected.
6. Tell them to quit Daybook (Command-Q), open it again, and click Allow if it asks. Their tasks and settings stay, because they live in `~/.config/daybook`.
7. Say in a line or two what is new, from `CHANGELOG.md`.

## Uninstall

Quit the app and remove it from the Dock. To delete everything it kept, they can run:
`rm -rf ~/.config/daybook ~/Library/Caches/daybook`
Do not run that for them unless they ask: it deletes their tasks and settings for good.

## Never
- Send, reply to, draft, label or archive email or messages.
- Ask for passwords, API keys or codes in the chat.
- Upload anything from `~/.config/daybook/`.
- Create scheduled tasks without asking first.

## If something looks wrong
- Hours stay at 0: they have not used Claude Code on this Mac yet, or the app has no full access (its menu has **Permissions**).
- The Dock shows a letter instead of the tick: quit the app and open it again.
- Stale numbers: delete `~/Library/Caches/daybook/`. It is rebuilt.
