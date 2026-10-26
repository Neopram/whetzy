---
title: "Community guidelines and how to report"
last_updated: "2026-10-02"
effective_date: "pending publication"
language: "en"
status: "DRAFT — pending professional review (H.20) and owner confirmation of the support contact. The essentials (Terms §7: rules and what happens to a report) are published since ADR-76"
version: "1.0.0"
---

# Community guidelines and how to report

**DRAFT — not published.** No user sees this text yet; it is not loaded by any i18n key or
app route. It is written to cover the minimum Apple App Store Review Guideline **1.2 / 1.2.1**
(user-generated content) requires: at least one of objectionable-content filtering, a report
mechanism, the ability to block, or published contact information. Confirmed in
`docs/store/app-store-review-checklist.md` (rows 1.2 and 1.2.1, 2026-09-30): none of the four
exist today.

## 1. What this covers

The `username` and `display_name` a person chooses at signup are the only text another user
can see today in Whetzy: in duel challenges (you challenge someone by `username`, it appears
in the push notification "X challenged you to a duel") and in league leaderboards. Whetzy has
no forums, comments, messages, or content a user publishes for others to read — these
guidelines cover only the chosen name.

## 2. What is not allowed in a username or display name

- Insults, hate speech, or harassment directed at a person or group.
- Impersonating another person, Whetzy, or its team.
- Explicit sexual, violent, or illegal content.
- A third party's contact information without their permission.

## 3. How to report another user

In the league and in your duels, next to each person's name there is a "⋯" button: **Report
or block**. Pick the reason (inappropriate name, harassment, spam or something else) and send
it; it reaches us right away and we review it. You can also email
**[SUPPORT CONTACT PENDING CONFIRMATION — `support@whetzy.com`, which the app already shows in
Profile → Settings → Help and contact; the domain has Cloudflare email routing active, but no
one has confirmed the rule for that mailbox exists]** with the exact username and, if
possible, a screenshot.

## 4. Blocking another user

From the same "⋯" button, **Block**: that person can no longer challenge you to duels, any
pending duels between you can't be played, and you won't see each other in the league. You can
undo it in Profile → Settings → Blocked users.

## 5. What we do with a report

We review the reported name against the rules in point 2. If it violates them, we replace it
with a generic name and notify the corresponding account by email. Repeated violations may
lead to account suspension.

---

**Status**: DRAFT, not published. Pending: (a) owner confirmation of the contact mailbox;
(b) professional review (H.20); (c) deciding whether this lives in
`frontend/src/i18n/{es,en}/legal.json` as its own page or inside the published Terms.
Reporting and blocking are now in the app (App Store 1.2, 2026-10-26): reports email the owner
and wait in Admin → Reports until resolved.
