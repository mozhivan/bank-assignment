# 43: MN-1 sample notes name a Contact that Gulf Pearl Foodstuff Trading doesn't have

**Task:** bug (found in T-066, 2026-12-10) · **Track:** change · **Source:** [`logs/05-prototype-build.md`](../../../logs/05-prototype-build.md) (PROBLEM "Small content and wording issues…")

**Delivers:** AS-4.1, FR-030 (sample notes match the seeded Contacts)

**Blocked by:** none

**Status:** done

## What's wrong

- MN-1 says the RM met "Rania (finance manager)". The README's demo script uses MN-1 with Gulf Pearl Foodstuff Trading.
- Gulf Pearl's seeded Contacts are Ahmed Nasser (Owner) and Saeed Al Suwaidi (Finance manager). The person the notes name can't be ticked as an attendee, and the Draft summary names Rania while the email goes to Saeed.
- MN-2 and MN-3 name Khalid and Fatima. Check them against their Customers' Contacts the same way.

## What to build

- Make each sample's Contact exist on its Customer. The simplest fix is to rename the person in the notes and the mock scripts to the seeded finance manager. Adding the Contact to the seed also works.
- Update the MN scripts, the backend tests and the frontend fixtures that quote the notes.

## Acceptance criteria

- [x] A test checks that every person MN-1 to MN-3 names is a seeded Contact of the Customer the README pairs it with. (`tests/unit/test_followup_sample_contacts.py`; MN-2 is paired with Desert Falcon Logistics, MN-3 with the first catering Customer)
- [x] The README's demo step 4 still reads correctly. (it names no person; Saeed Al Suwaidi is now both the Contact to tick and the person in the notes)
