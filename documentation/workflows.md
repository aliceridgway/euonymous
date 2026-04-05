# Workflows

End-to-end process descriptions for Euonymous. Authoritative rules and vocabulary are in `documentation/domain-definition.md` and `documentation/glossary.md`.

---

## Household and membership

### Create household

1. User provides a household name.
2. System creates the household and creates a **member** for the user with **role** owner.

### Invite member (owner)

1. Owner provides an email address.
2. System records an **invitation** and sends email with an acceptance link.

### Accept invitation

1. Recipient opens the link.
2. Recipient signs in or registers.
3. System adds the user to the household as a **member** with `role=member`.

```mermaid
flowchart TD
  A[Owner sends invite] --> B[Invitation stored + email sent]
  B --> C[Recipient opens link]
  C --> D{Authenticated?}
  D -->|No| E[Login or register]
  E --> F[Add member with role member]
  D -->|Yes| F
```

### Leave household

1. User chooses to leave.
2. System removes the **member** row for that user and household.

Branching:

- **User is owner and other members exist:** user must nominate a new owner; system sets that **member**’s **role** to owner, then removes the leaving user’s membership.
- **User is sole member:** household is **deactivated**; user’s membership is removed.
- **User had primary household = this one:** if they still belong to multiple others, prompt to pick a new **primary household**; if exactly one other remains, that one becomes primary automatically.

```mermaid
flowchart TD
  L[User leaves household] --> O{Is owner?}
  O -->|No| R[Delete member]
  O -->|Yes| M{Other members?}
  M -->|No| D[Deactivate household + delete member]
  M -->|Yes| N[Nominate new owner]
  N --> U[Update nominee to role owner]
  U --> R
  R --> P{Left primary and multi-household?}
  P -->|Yes| PH[Prompt new primary]
  P -->|One other household| AUTO[Set other as primary]
  P -->|No| END[Done]
  PH --> END
  AUTO --> END
```

### Change primary household

1. User selects a household they belong to.
2. System stores that household as the user’s single **primary household**.

### List households

1. User requests their households.
2. System returns active memberships only (**deactivated** households omitted).

---

## Repertoire (dishes and recipes)

### Create dish (minimal)

1. User provides a **dish** name (unique within the **household**).
2. System creates the dish with an empty **recipe** (allowed).

### Add recipe lines, method, or URL

1. User opens a dish.
2. For each **recipe item:** user supplies **ingredient** name (and optional **quantity** / **unit**). System resolves or creates **ingredient** records (names unique per household).
3. Optionally user adds **method** and/or recipe URL.

### Update recipe items

1. User edits line name, **quantity**, or **unit** on a **recipe item**.
2. If the new ingredient name does not match an existing **ingredient**, system creates a new **ingredient** for that name.

### Remove dish

1. User requests removal.
2. If the **dish** appears on a **menu** or **schedule**, system shows a warning.
3. If user cancels, stop.
4. If user confirms: remove dish from affected **menus** and **schedule** **meals**, then **soft-delete** the dish.

```mermaid
flowchart TD
  X[Remove dish] --> W{On menu or schedule?}
  W -->|No| S[Soft-delete dish]
  W -->|Yes| C{User confirms?}
  C -->|No| STOP[Abort]
  C -->|Yes| R[Strip from menus + schedule]
  R --> S
```

---

## Schedule

### Add meal (by dish name, date, mealtime)

1. User provides **dish** name, **mealtime**, and calendar date. User may check **leftovers** (default off → `leftovers=false`).
2. System finds a **dish** by name in the household; if missing, creates a dish (and empty recipe) with that name.
3. System finds or creates a **day** for that date.
4. System finds or creates a **meal** for that **mealtime** on that day (a day cannot have two meals with the same mealtime).
5. If the **dish** is already on that **meal**, reject with message: `'<dish-name> has already been added'`.
6. Otherwise add the dish reference to the **meal** with the chosen **leftovers** value.

```mermaid
flowchart TD
  A[Add meal] --> B{Dish exists by name?}
  B -->|No| C[Create dish]
  B -->|Yes| D[Load dish]
  C --> D
  D --> E{Day exists for date?}
  E -->|No| F[Create day]
  E -->|Yes| G[Load day]
  F --> G
  G --> H{Meal exists for mealtime?}
  H -->|No| I[Create meal]
  H -->|Yes| J[Load meal]
  I --> K{Dish already on meal?}
  J --> K
  K -->|Yes| R[Reject: already added]
  K -->|No| L[Add dish to meal with leftovers flag]
```

### Update leftovers on a scheduled meal

1. User selects an existing **dish** row on a scheduled **meal**.
2. User toggles **leftovers** on or off.
3. System updates only that meal–dish link (**dish** name and **mealtime** are not changed in this flow).

### Remove dish from meal

1. User removes a **dish** from a **meal**.
2. If that was the only dish on the **meal**, delete the **meal**.
3. If that was the only **meal** on the **day**, delete the **day**.

### View schedule

1. System presents **days** with **meals**, ordered by date then **mealtime**.
2. Dishes with **leftovers** show a clear visual indicator (e.g. a **Leftovers** badge).

---

## Menus

### Create menu

1. User provides a **menu** name and day count *N* (e.g. 5).
2. User adds **meals** to each of the *N* **menu days** (each **menu day** needs at least one **meal**). When adding a **dish** to a meal, user may mark **leftovers** (default off).
3. User saves when every **menu day** has at least one **meal**.

### Update menu

1. User may rename the menu, change *N*, add/remove/reorder **menu days** and **meals**, and toggle **leftovers** on any dish on any meal.
2. Invariants: at least one **menu day**; each **menu day** has at least one **meal**.
3. If this **menu** was previously **applied** to a **schedule**, changing the **menu** does **not** change the **schedule**.

### Apply menu to schedule

1. User selects a **menu** and a start date.
2. System computes the calendar range: start date through start + *N* − 1 days.
3. System checks for existing **scheduled** **meals** in that range.
4. If none: delete any **days** in range (if implementation stores empty days—typically only days with meals exist), then copy each **menu day**’s **meals** to the corresponding calendar **day** (dish references and **leftovers** flags on each link).
5. If some exist: user chooses **overwrite** (existing **meals** in range are removed/replaced per domain rule: meals in apply range deleted, then menu copied) or **cancel**.

Domain rule: applying a **menu** deletes existing **scheduled** **meals** within the apply range when the user proceeds with overwrite.

```mermaid
flowchart TD
  AP[Apply menu + start date] --> CH{Meals exist in range?}
  CH -->|No| OW[Replace range + copy menu days to days]
  CH -->|Yes| U{User choice}
  U -->|Overwrite| OW
  U -->|Cancel| X[Abort]
```

---

## Shopping lists

### Create list and add items manually

1. User creates a **shopping list**.
2. User adds an item with a name, optional **quantity** (default 1 if omitted), optional **unit**.
3. If another item on the same list has the same name **and** the same **unit** (including both having no unit where that counts as a match per product rules), **merge**: add quantities into the existing line instead of duplicating.
4. User may edit any item’s name, **quantity**, or **unit** without extra prompts.

### Delete shopping list

1. User deletes the list.
2. System deletes all **shopping list items** on that list.

### Import from scheduled meals (date range)

1. User selects a **shopping list** and a date range (inclusive bounds as product defines).
2. System collects every **dish** scheduled in that range (a **dish** may appear multiple times across **meals**).
3. For each occurrence, if **leftovers** is **true** for that meal–dish link, **skip** it (no lines from that occurrence).
4. For each remaining occurrence, expand **recipe items**:
   - **Shopping list item** name ← **ingredient** name.
   - **Quantity** ← **recipe item** **quantity**, or `1` if missing.
   - **Unit** ← **recipe item** **unit**, or unset if missing.
5. Consolidate like-for-like lines (same name, same **unit**): sum **quantities**.
6. After import, later **schedule** changes in that range do **not** update this list (snapshot semantics).

```mermaid
flowchart TD
  I[Import: date range] --> G[Gather scheduled dish occurrences in range]
  G --> E[Expand recipe items for non-leftovers occurrences only]
  E --> M[Map to list lines + merge same name+unit]
  M --> D[Persist items; no link back to schedule]
```

---

## Cross-cutting notes

- All workflows above are scoped to a **household** unless stated (e.g. **primary household** is user-scoped).
- Multi-aggregate steps (create **dish** while adding a **meal**, **apply menu**, **import** to list, **remove dish** with cleanup) are application-level orchestration; see `documentation/aggregate-boundaries.md`.
