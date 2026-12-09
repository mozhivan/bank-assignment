# 30: T-056 Arabic, right-to-left layout and accessibility pass

**Task:** T-056 · **Track:** track-e · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-056-arabic-right-to-left-layout-and-accessibility-pass)

**Delivers:** FR-110, FR-111, AS-7.1, AS-7.2, AS-7.3, NFR-009

**Blocked by:** 25 (T-051), 27 (T-053), 28 (T-054), 29 (T-055)

**Status:** done

## What to build

- Complete `ar.json`, check every page in RTL, keep generated content in `dir="ltr"` blocks, and keep the language choice across reloads.
- Keyboard navigation, visible focus and WCAG AA contrast on the main flows.

## Acceptance criteria

- [x] Every page is fully translated and mirrors correctly, generated text stays left-to-right, and keyboard-only use of the main flows works. (`src/__tests__/arabic.test.tsx`: every page rendered in Arabic, no interface text left in English, generated text LTR, `<html dir="rtl">` and Radix's direction set; layout uses logical classes only. `src/__tests__/accessibility.test.tsx`: keyboard-only sign-in, trace, Q&A and Follow-up to approval, and AA contrast on the theme. The mirrored layout was not looked at by eye: that is part of T-066's manual pass.)
