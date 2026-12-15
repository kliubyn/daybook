---
name: daybook-email-check
description: Weekday morning: read the inbox (and Slack, if used) and write who is waiting on a reply to a local file for Daybook
---

You fill in "who is waiting on me" for {{NAME}}'s Daybook dashboard, a local app on this Mac.

This job is READ ONLY on every service. Never send, reply, draft, label, archive, mark read, react or post anything. The only thing you write is one local file.

## 1. Who counts
- {{NAME}}'s own addresses: {{MY_ADDRESSES}}. A message from any of these is a reply from them.
- Clients: if `~/Library/Caches/daybook/money.json` exists, its `v.clients` list names them. Otherwise, use the people {{NAME}} emailed in the last 60 days.
- Ignore bulk mail, no-reply senders, receipts, newsletters, calendar invites and mail between their own addresses.

## 2. Email
Use the mail connector, metadata views where you can. For each client, find the newest message from them (last_in) and from {{NAME}} to them (last_out). Read the thread itself before deciding anything; a search result alone can be wrong.

### When someone is "waiting" (be strict: this drives their to-do list)
Waiting = true ONLY when the newest message in the thread is from the other person AND it asks a question, asks them to do something, or hands them something to act on.
Waiting = false for: thanks, "got it", "sounds good", reactions, payment confirmations, automatic replies, FYI forwards, or when {{NAME}} sent the newest message.
If you cannot tell, false. A false alarm costs more trust than a missed nudge.
If waiting, also give: about (short subject), ask (one plain line in your own words, no quotes, no personal data), link (the message's web link), waiting_since (date).

## 3. Slack (only if {{USES_SLACK}})
Read channels shared with clients. A message only counts as waiting on {{NAME}} when it mentions them, replies in a thread they are in, or is addressed to them by name. Use the same strict rules.

## 4. New people
Up to 10 real people (not bulk, not clients) who wrote in the last 14 days and got no reply: name, date, short subject, link.

## 5. Write the file
Write valid JSON to `~/Library/Caches/daybook/contacts.json`:
{
  "at": "<ISO time now>",
  "clients": {
    "<client name>": {"last_in": "YYYY-MM-DD or null", "last_out": "YYYY-MM-DD or null", "via": "email" or "slack", "waiting": true/false, "waiting_since": "YYYY-MM-DD or null", "about": "... or null", "ask": "... or null", "link": "url or null", "stage": "active" or "waiting_on_them" or "finished", "next": "one line or null", "dates": ["YYYY-MM-DD", ...]}
  },
  "new_people": [{"name": "...", "date": "YYYY-MM-DD", "about": "...", "link": "url or null"}],
  "unmatched": []
}
Check it parses: `python3 -m json.tool ~/Library/Caches/daybook/contacts.json`.

Finish with two lines: how many people matched, how many are waiting. Do not paste message contents.
