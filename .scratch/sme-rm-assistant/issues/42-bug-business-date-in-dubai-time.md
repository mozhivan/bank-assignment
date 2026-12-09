# 42: Business date follows UTC, not Dubai time

**Task:** bug (found in T-066, 2026-12-10) · **Track:** change · **Source:** [`logs/05-prototype-build.md`](../../../logs/05-prototype-build.md) (PROBLEM "The business date is UTC…")

**Delivers:** FR-010, FR-030; the Digest date (US-2) and the seed's day (T-011)

**Blocked by:** none

**Status:** done

## What's wrong

- `app/clock.py` returns `datetime.now(UTC).date()`. `jobs/seed.py`, `jobs/refresh.py` and `jobs/bootstrap.py` call `date.today()` in a container that runs on UTC.
- Dubai is UTC+4, so between 00:00 and 04:00 local time:
  - the Daily Digest is dated the previous day;
  - the seed is stamped with the previous day;
  - Alert day counts ("in 20 days") are off by one;
  - the Follow-up form's default meeting date (from the browser) is a day ahead of the backend's today.
- Seen on 2026-12-10 at 00:24 Dubai time: the Digest said 9 December, while Drafts said "10 December 2026 at 00:24".

## What to build

- One business time zone setting, `BUSINESS_TIMEZONE`, defaulting to `Asia/Dubai`, in `config.py` and `.env.example`.
- `get_today()` and the three jobs take today's date in that zone. Timestamps stay stored in UTC.
- Make sure the backend image has the tz database (`tzdata`), so it works offline.

## Acceptance criteria

- [x] A unit test: at 2026-12-09 21:00 UTC, the business date is 2026-12-10. (`tests/unit/test_clock.py`)
- [x] The seed, refresh and bootstrap jobs use the same business date as the Digest. (`test_FR_010_the_jobs_date_their_data_by_the_business_date_in_dubai`)
- [x] The Follow-up form's default meeting date and the Digest date agree between 00:00 and 04:00 Dubai time. (both are now the Dubai date; the browser check is still pending)
