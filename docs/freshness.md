# Freshness and external collection trigger

Checked 27 December 2026 (UTC). Data snapshot used for the round 11 check:
`2026-12-27T12:40:35Z`.

## Measured gap between scheduled runs

The collect workflow asks GitHub for `*/30 * * * *`, but GitHub only ran it 10
times as a scheduled job in the recorded history. The ten scheduled runs were
from `2026-12-25T07:56:34Z` to `2026-12-27T09:15:17Z`.

| Gap | Hours |
| --- | ---: |
| Shortest | 3.44 |
| Median | 5.56 |
| Longest | 7.66 |

All nine gaps between scheduled runs were longer than 3 hours. The expected
30-minute gap did not happen. Manual, push and pull-request runs in the same
history are separate events and are not included in these gaps.

## What the site now does

- The header shows the data age in plain words, for example
  `data is 2 hours 30 minutes old`.
- A clear amber banner appears on the home page when the newest data is
  **90 minutes old or more**. It says the page may be out of date, gives the
  age in words and the last collection time. The age and banner refresh every
  minute while the page stays open.
- The banner is hidden while data is less than 90 minutes old. A fresh snapshot
  does not show a stale warning.

## Trigger that does not depend on GitHub cron

`.github/workflows/collect.yml` now accepts:

- `workflow_dispatch` — the manual **Run workflow** button in GitHub Actions.
- `repository_dispatch` with event type `collect-now` — an external ping.

The existing scheduled trigger and the collector code are unchanged.

### What to add (free, no paid service)

1. Create a GitHub fine-grained personal access token for
   `rommel-exe/breadth` with **Actions: read and write** (or Contents: read and
   write if the token is used only for dispatch; Actions: write is enough for
   this endpoint). Save it with your free external ping service. Do not commit
   the token to this repository.
2. In a free external ping service (for example cron-job.org, a free
   GitHub Actions schedule in another repository, or any home machine cron),
   send a POST every 10–15 minutes to:

   ```text
   https://api.github.com/repos/rommel-exe/breadth/dispatches
   ```

   Headers:

   ```text
   Accept: application/vnd.github+json
   Authorization: Bearer <YOUR_FINE_GRAINED_TOKEN>
   Content-Type: application/json
   User-Agent: breadth-freshness-ping
   X-GitHub-Api-Version: 2022-11-28
   ```

   Body:

   ```json
   {"event_type":"collect-now"}
   ```

   A successful dispatch returns HTTP `204 No Content`. The collect workflow
   starts within seconds and normally takes 1–3 minutes to collect and push.
3. Check the Actions page after the first ping: the `Collect news feeds` run
   should show event `repository_dispatch`. On the live site the age should
   drop below 90 minutes and the stale banner should disappear.
4. Optional local test with a token in your shell (never commit it):

   ```bash
   curl -i -X POST \
     -H "Accept: application/vnd.github+json" \
     -H "Authorization: Bearer $BREADTH_PING_TOKEN" \
     -H "Content-Type: application/json" \
     -H "User-Agent: breadth-freshness-ping" \
     https://api.github.com/repos/rommel-exe/breadth/dispatches \
     -d '{"event_type":"collect-now"}'
   ```

Without an external pinger, GitHub's throttled cron remains the only automatic
trigger, so gaps of several hours can still happen. The banner will show that
the data is stale instead of presenting it as latest.
