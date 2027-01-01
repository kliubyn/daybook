# Daybook

A calm look at your workday, every time you sit down at your Mac.

![Daybook in demo mode, with made-up names and figures](assets/screenshot.png)

Daybook greets you, shows what is waiting on you today, how long you have been at it, when you usually start, and the habits you are keeping. It is one page that Claude installs as a Mac app, and it keeps everything on your Mac.

**Mac only.** You need the [Claude desktop app](https://claude.ai/download).

## Install

Ask Claude (in the Code tab of the desktop app):

> Install the Daybook skill from github.com/kliubyn/daybook and set it up for me.

Or copy the skill yourself, then ask Claude to "install Daybook":

```bash
git clone https://github.com/kliubyn/daybook.git /tmp/daybook && mkdir -p ~/.claude/skills && cp -R /tmp/daybook/skill ~/.claude/skills/daybook
```

Claude publishes your own private copy of the page. Open it, choose **Install as app**, and open Daybook from the Dock. It asks your name and currency, and you are done.

## What it reads

- **Time at your Mac**: when the Mac is in use, to count your hours. For days before you installed it, the visit times in your browser history (Dia, Arc, Chrome, Brave, Edge, Vivaldi), never the addresses. Never what you do on it.
- **Claude Code on this Mac**: when your chats start and stop, and how many tokens they use. Never what you wrote.
- **What you type in**: tasks, streaks and savings, kept in `~/.config/daybook`. Nothing is uploaded.

## Extras

Each one is optional. Ask Claude to set it up:
- **Email check**: before your day starts, a read-only check lists who is waiting on your reply.
- **Calendar**: your next meeting under the greeting (Google Calendar or Notion Calendar).
- **Income**: this year against your goal, from your own invoices.
- **Site stats**: views on your own sites, from Plausible or PostHog.

## Update

Daybook does not update itself. Ask Claude:

> Update the Daybook skill from github.com/kliubyn/daybook.

Then quit Daybook and open it again. Your tasks and settings stay. What changed is in the [changelog](skill/CHANGELOG.md).

## Uninstall

Quit the app and remove it from the Dock. To delete everything it kept:

```bash
rm -rf ~/.config/daybook ~/Library/Caches/daybook
```

## Make changes

The page is `src/index.src.html`; the small Python reader it runs on your Mac is `src/reader.py`. `src/build.sh` puts them together into `skill/app/index.html`.

## License

MIT. Made by [Supercharged](https://supercharged.design).
