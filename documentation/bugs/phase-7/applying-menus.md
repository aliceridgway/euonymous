# Bug

## Steps to reproduce
1. Create a household
2. Navigate to the menus tab
3. Create a new menu with name 'Week 1'.
4. Add one meal with mealtime 'Dinner' for 7 days.
5. Click 'Apply menu...'
6. Select today's date
7. Navigate to the Schedule

## Expected results
The schedule contains meals for the next 7 days

## Actual results
The schedule contains meals for the first day of the menu.

## Investigation

**Conclusion: not a backend apply bug.** `apply_menu_to_schedule` loads the persisted menu and, for each menu day index `i`, attaches dishes to schedule date `start_date + i` (see `backend/meal_planning/application/use_cases/menu.py`). Multi-day menus are written across consecutive calendar dates as intended.

**Why the schedule UI shows only one day:** `frontend/src/pages/SchedulePage.tsx` initializes the schedule query with `rangeEnd = today` and `rangeStart = today − 6` (seven days **ending** on today). Applying a menu with **start date = today** places meals on today, tomorrow, … (forward). Only **today** falls inside that default `[start, end]` window; later days are **outside the requested range**, so the API returns a single `days[]` entry and the page looks like “only the first menu day” applied—even if the server stored all seven.

**Related product gap:** `frontend/src/pages/MenusPage.tsx` creates a menu with a **single** `days` entry (“Create menu (1 day)”). Building a seven-day menu requires the detail page (`+ Add day`, dishes on every meal per validation), **Save changes**, then apply. Apply always uses **saved** menu data from the API, not unsaved editor state.

**Suggested fix direction (for a follow-up change):** align the schedule default range with “apply from today”—for example default `rangeStart`/`rangeEnd` to a forward-looking week (today through today+6), or widen the default window to include both past and future, and/or nudge the range after a successful apply so the applied span is visible.

## Fix Plan

### Goal
After applying a menu from **today** for **N** days, opening the Schedule should show those **N** consecutive days without the user manually changing Start/End.

### Primary fix (schedule default range)
1. **File:** `frontend/src/pages/SchedulePage.tsx`
2. **Change:** Initialize `rangeStart` / `rangeEnd` to a **forward-looking** 7-day inclusive window: `today` … `today + 6`, reusing the existing `addDays` helper (e.g. `start = today`, `end = addDays(today, 6)` with one consistent definition of calendar “today” on this page).
3. **Add-meal form defaults:** `defaultValues.date` should stay aligned with the first day users are likely to edit—set it to the same `start` (or `rangeStart`) used for the query so “Add meal” targets the visible window by default.
4. **Verification (manual):** Create/save a 7-day menu, apply with start date = today, go to Schedule → seven days with meals visible. Adjust Start/End and confirm API still respects inclusive range and 366-day cap.
5. **Backend:** No API or use-case changes required for this bug.

### Optional hardening (same PR or follow-up)
- **Deep-link from apply:** On successful apply in `MenuDetailPage.tsx`, navigate to the household schedule with `start_date` / `end_date` query params (derived from apply `startDate` and menu `day_count` from the last known menu payload or a refetched summary) so the visible range always covers the applied span even if defaults change later.
- **Calendar “today” consistency:** **Done** in the primary fix — `SchedulePage` uses local `YYYY-MM-DD` helpers so defaults align with `<input type="date">`.

### Separate UX improvement (lower priority than schedule default)
- **Menus list create flow:** `MenusPage.tsx` only POSTs one day; rename/copy (“1 day”) is accurate but weak for “Week 1”. Follow-up: optional `day_count` + template meals, or a prominent link to the detail page to add days, so fewer users assume a week was created from the list form alone.

### Tests
- Add or extend a **frontend** test only if the project already covers pages with RTL/Vitest; otherwise rely on manual checks above. **Backend** menu apply tests already assert correct writes for the requested range; no new test is strictly required for the default-window fix.

### Documentation
- After implementing, add a one-line note under this bug or in `documentation/CHANGELOG.md` that the schedule default view is forward-looking for alignment with menu apply.

## Status

**Fixed (2026-04-05):** `frontend/src/pages/SchedulePage.tsx` defaults the schedule query to **seven local calendar days starting today** (`today` … `today + 6` inclusive). The add-meal form’s default date matches that range start. `localIsoDate` / `addLocalDays` keep defaults consistent with date inputs.