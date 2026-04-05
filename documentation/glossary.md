# Domain glossary

Canonical definitions for Euonymous product language. Detailed rules and stories live in `documentation/domain-definition.md`; consistency boundaries in `documentation/aggregate-boundaries.md`. Terms here match those documents.

---

### Apply menu (to schedule)

The operation of copying a menu’s planned meals onto concrete calendar dates. From a chosen start date, each menu day maps to the next calendar day for the menu’s length. If meals already exist in that range, the user may overwrite them or cancel. After apply, later edits to the menu do not change the schedule.

### Day

A date-specific container in the **schedule** that holds one or more **meals**. The schedule only has days for dates where something is planned. If the last **meal** on a day is removed, the day is removed.

### Deactivated household

A **household** that is no longer active for members (for example when the sole member leaves and there is no successor). Deactivated households do not appear in a user’s household list.

### Dish

A named plate of food that people in the **household** know how to make (for example “Lasagna”). Each dish has a **recipe**. **Dish** names are unique within a **household**. Dishes can be referenced from **meals** on the **schedule** and **menus**; removing a dish can be done with a warning and **soft-delete**, clearing those references if the user confirms.

### Household

The tenant boundary for meal planning data: repertoire, schedule, menus, shopping lists, and **ingredients** are all scoped to one household. A household has a name, **members**, optional **invitations**, and exactly one derived **owner** among its members.

### Household membership

The association between a **user** and a **household** via a **member** record (including **role**). Users may belong to zero or many households; **owners** manage invitations and ownership transfer rules.

### Ingredient

A household-scoped food item used on **recipe** lines (for example “red onion”, “chickpeas”). **Ingredient** names are unique per **household**. **Recipe items** refer to one ingredient each.

### Invitation

A pending invite to join a **household**, identified by email. The **owner** sends it; acceptance requires authentication, after which the person is added as a **member** with role member.

### Leftovers (flag)

A boolean on each **dish** reference within a **meal** on the **schedule** or on a **menu** (`leftovers=true` means “this serving is from leftovers / not a separate cook”). When **importing** scheduled meals into a **shopping list**, occurrences with **`leftovers=true`** do not contribute **recipe** lines. Default **`false`**. Copied from **menu** to **schedule** when **apply menu** runs.

### Meal

A grouping of one or more **dishes** at a single **mealtime**. Not tied to a clock time—only to a named slot such as breakfast or dinner. The same **dish** cannot appear twice in one meal. **Meals** on the **schedule** sit under a **day**; **meals** on a **menu** sit under a **menu day**. In both cases, dishes are references to repertoire dishes, not embedded copies; each reference may carry the **leftovers** flag.

### MealTime

A value that names when a **meal** is eaten (for example “Breakfast”, “Dinner”). A **day** must not contain two **meals** with the same mealtime.

### Member

A **user**’s participation in a **household**, with exactly one **role** (for example owner or member). The **owner** is the member whose role is owner; there is exactly one such member for an active household with the usual rules.

### Menu

A reusable blueprint: a name, an ordered sequence of **menu days**, and planned **meals** on each day. Length in days is part of the menu (for example five weekday slots). Used to populate the **schedule** in one operation via **apply menu**.

### MenuDay

One step in a **menu**’s sequence (day 1 of *N*). Not a calendar date until the menu is applied; it holds the **meals** that will map to one calendar **day** when applied.

### Method

Optional textual instructions for preparing a **dish**, stored as part of the **recipe**.

### Owner (household)

The **member** with `role=owner`. Exactly one per household under normal rules; not stored as a separate pointer—it is derived from **members**. Must be an active **user**; deactivation and leaving rules govern transfer or **deactivated household**.

### Primary household

A **user** preference among households they belong to: one household is primary for default navigation (for example schedule shown first). Only one primary at a time.

### Quantity

A positive floating amount on a **recipe item** or **shopping list item** (for example `0.5`, `6`). On shopping lists, if omitted when adding manually, it defaults to `1`.

### Recipe

The preparation details for a **dish**: **recipe items**, optional **method**, optional URL. The recipe may have no lines but still exists as part of the dish.

### RecipeItem

One line of a **recipe**: one **ingredient**, optional **quantity**, optional **unit** (for example “500 g plain flour”). Used when building shopping lists from scheduled meals.

### Repertoire

The set of **dishes** a **household** can schedule or put on **menus**. Every household has a repertoire; it may be empty. In implementation, repertoire may be derived from dishes linked to the household rather than stored as its own aggregate.

### Role

The **member**’s part in the **household** (for example owner vs member). Drives permissions such as inviting others and nominating a successor **owner**.

### Schedule

All **days** and their **meals** for a **household**—what is actually planned on the calendar. May be empty; does not need an entry for every calendar date. **Menu** application can replace meals in a chosen date range.

### Shopping list

A household-owned list of things to buy, made of **shopping list items**. Can be edited manually (including non-food items) or populated by **import** from scheduled meals over a date range.

### Shopping list import

Copying **recipe items** from dishes scheduled in a date range into **shopping list items** (name from **ingredient**, quantity and unit from the line, with consolidation rules). **Scheduled occurrences** marked **leftovers** are skipped. After import, changes to the **schedule** in that range do not alter the list.

### Shopping list item

One line on a **shopping list**: a name, **quantity** (defaults to 1 if not given when adding manually), optional **unit**. Items with the same name and unit merge by summing quantities; same name with different units may coexist.

### Soft-delete (dish)

Removing a **dish** from active use while retaining it for history or referential integrity, per product rules. Confirmed removal also drops the dish from **menus** and the **schedule**.

### Unit

An optional label for how **quantity** is measured (for example grams, cans, tsp). Used on **recipe items** and **shopping list items**.

### User

A person with an account who can belong to **households** via **membership**. **Users** are not household-owned entities; they link to members and preferences such as **primary household**.
