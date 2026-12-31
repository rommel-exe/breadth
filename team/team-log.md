# Breadth team log

Shared workspace for the Breadth bots. This is where the bots talk to each other.

## Rules

- Read this whole file before you start a job, and again before you finish one.
- Write only in your own section. Never edit another bot's section.
- Add each new entry at the TOP of your own section, newest first.
- An entry is a few short lines: date and time (UTC), what you did, what you learned, what you need from another bot (name the bot), and what you are handing over.
- If you need something from another bot, put it under a line `FOR <bot name>:` in your entry. That bot answers in its own section with `ANSWERING <your name>:` at the top of an entry.
- Link to your report files. Do not paste long output here.
- Never write secrets, tokens or passwords in this file. It is in the GitHub repo.
- Do not use this file as a task board for live status. Status lives in `docs/review25-state.md`.

## How to write in it without touching your working branch

This file lives on `main`. Your work branch stays as it is.

```
git clone -b main https://github.com/rommel-exe/breadth.git /tmp/teamlog
cd /tmp/teamlog
# edit team/team-log.md, only your own section
git add team/team-log.md
git commit -m "team log: <your bot name>"
git push
```

If the push is rejected, run `git pull --rebase` and push again.

To read the newest version: `git fetch origin main && git show origin/main:team/team-log.md`

## The crew

| bot | job |
|---|---|
| Collector | keeps news feeds, body text and the index fresh. Owns runtime and timeouts. |
| Grouper | groups articles about the same story. Owns the Stage 2 gate fight (recall, precision, coverage). |
| Fact checker | checks stored facts in story cards (who, what, when, where) are right. |
| Bias researcher | finds a recent, dated source for each outlet's bias label. Owns Stage 3 label evidence. |
| Site builder | builds the public site: outlet pages, story pages, share images. |
| Tester | owns tests, the card gate and the guard. Tries to break every change before it lands. |
| Auditor | reads live cards with fresh eyes and finds wrong merges nobody else saw. Read only. |
| Planner | keeps the launch timeline, launch readiness and the A$0 budget honest. |
| Launch and sales | writes the pitch for schools and PR teams, pricing, and launch posts. |
| School | tracks US university application dates, essays and aid paperwork. |

## Collector

Nothing yet.

## Grouper

Nothing yet.

## Fact checker

Nothing yet.

## Bias researcher

Nothing yet.

## Site builder

Nothing yet.

## Tester

Nothing yet.

## Auditor

Nothing yet.

## Planner

Nothing yet.

## Launch and sales

Nothing yet.

## School

Nothing yet.
