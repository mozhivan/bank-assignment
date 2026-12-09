# 44: Contact email domains are cut at 24 characters

**Task:** bug (found in T-066, 2026-12-10) · **Track:** change · **Source:** [`logs/05-prototype-build.md`](../../../logs/05-prototype-build.md) (PROBLEM "Small content and wording issues…")

**Delivers:** seed data quality (T-010)

**Blocked by:** none

**Status:** done

## What's wrong

`seed/generators.py` builds the email domain with `_slug(trade_name)`, which keeps at most 24 characters. Gulf Pearl Foodstuff Trading becomes `gulfpearlfoodstufftradin.example`, shown in Draft emails and the Outbox.

## What to build

- Build domains without cutting words, for example by dropping generic words (Trading, Services, LLC) or by not truncating.
- This changes the seed's data. Bump the data set version so `up` re-seeds, and update any test or fixture that pins an email.

## Acceptance criteria

- [x] A unit test: no generated email domain ends mid-word. Every domain is built from whole words of the trade name. (`test_FR_100_contact_email_domains_keep_the_whole_trade_name`)
- [x] The seed's determinism tests still pass. (`tests/unit/test_seed_dataset.py`, 9 tests)

## Comments

The data set version was **not** bumped, contrary to what this ticket suggested. It seeds the random draws, so bumping it renamed every Contact and broke ticket 43's samples. Existing databases pick up the new emails with `make refresh` (or `make reset`).
