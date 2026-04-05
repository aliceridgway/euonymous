# Design Change

## Brief
On household schedules, display dates of each entry in the format `Monday 5th April`. Dates are currently displayed in the format 'YYYY-MM-DD'.

## Plan

### Summary

Show each schedule day’s heading on the household **Schedule** page as a human-readable label (`Weekday` + ordinal `day` + `Month`, e.g. **Monday 5th April**) instead of the raw API string `YYYY-MM-DD`. Keep ISO dates everywhere they are needed for keys, query params, and `<input type="date">` so behaviour stays aligned with the backend and existing local-date helpers on `SchedulePage`.

### Current behaviour

- `frontend/src/pages/SchedulePage.tsx` renders each day’s title as `{day.date}` (line ~182), which is the API’s calendar date in `YYYY-MM-DD` form.
- Range filters and the “Add meal” form correctly use native date inputs; those should stay as-is.

### Target behaviour

- Day **section headings** (the `<h3>` per day) use the brief’s display format.
- Parsing must treat `day.date` as a **local calendar** date (split `Y-M-D` and construct `new Date(y, m - 1, d)`), matching how the page already builds ISO strings with `localIsoDate`, so labels never shift by a day compared to the API due to UTC.

### Implementation steps

1. **Add a small formatter** (e.g. `frontend/src/lib/formatScheduleDayLabel.ts` or next to existing date helpers in `SchedulePage` if you prefer minimal files):
   - Input: `isoDate: string` in `YYYY-MM-DD`.
   - Parse as local calendar date; reject or fall back safely on malformed input if desired.
   - **Ordinal suffix** in English: `1st`, `2nd`, `3rd`, then `th`, with exceptions `11th`, `12th`, `13th`.
   - **Weekday and month names**: use `Intl.DateTimeFormat` with locale `en-GB` (or `en-GB-u-ca-gregory`) and options such as `weekday: 'long'`, `month: 'long'`, then assemble `Weekday` + ` ` + `5th` + ` ` + `April` (no comma, per brief).
2. **Use the formatter in `SchedulePage`**: replace the heading text with the formatted label; keep `key={day.date}` and all API payloads unchanged.
3. **Verify**: load a range that spans month boundaries and includes days 1, 2, 3, 11–13, 21–23 to confirm ordinals; confirm headings match the chosen range and match the date used when adding meals for that day.
4. **Quality gate**: `npm run lint` and `npm run build` in `frontend/`.

### Dependencies

- Prefer **no new npm packages**: `Intl` plus ~10 lines for ordinals is enough. If the team later standardises on a date library, the same label can be produced with a single format string (e.g. date-fns `do`).

### Out of scope (unless product expands the brief)

- Localising labels for non–UK English or other locales.
- Changing menu detail, shopping list, or other screens that mention “schedule” but do not list per-day schedule rows.
- Backend or OpenAPI changes (response shape stays `date` as ISO date string).

### Optional follow-ups

- **Accessibility**: add a visually hidden ISO date or `time` element with `dateTime` so assistive tech can expose an unambiguous machine date alongside the friendly label.
- **Tests**: a tiny unit test for the ordinal helper (and/or formatter) if you want regression protection without mounting the page.