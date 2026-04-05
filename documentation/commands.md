# Commands

Write-side intentions the application handles (mutations). They map to the flows in `documentation/workflows.md` and rules in `documentation/domain-definition.md`. **Queries** (read models such as schedule view or household list) are out of scope here; see workflows for read behaviour where it matters to a write.

## Conventions

- **Actor:** authenticated **user**; authorization is household-scoped (member of the target **household**, with **owner** where stated).
- **Household:** every command below targets a household unless noted as user-global.
- **Ids:** payloads refer to stable identifiers (`dish_id`, `menu_id`, etc.) where the UI has them; some flows still accept **dish name** where the domain explicitly uses name lookup (scheduling).
- **Rejection:** unless marked optional, failed preconditions should yield a clear error (domain message or code); idempotency is not required unless you add it in implementation.

---

## Household and membership

### `CreateHousehold`

| | |
| --- | --- |
| **Intent** | Start a new household with the actor as **owner**. |
| **Actor** | Any authenticated user. |
| **Payload** | `name` (household). |
| **Effects** | Create household; create **member** for actor with `role=owner`. |
| **Rejects** | Validation failures on `name` (product rules). |

### `InviteMember`

| | |
| --- | --- |
| **Intent** | Invite someone by email to join the household. |
| **Actor** | **Owner** of the household. |
| **Payload** | `household_id`, `email`. |
| **Effects** | Create **invitation**; send email with acceptance link. |
| **Rejects** | Not owner; invalid email; duplicate pending invite (if you define that). |

### `AcceptInvitation`

| | |
| --- | --- |
| **Intent** | Join a household from an invitation token or id. |
| **Actor** | Authenticated user (may be new account after registration). |
| **Payload** | `invitation_token` (or `invitation_id` + proof); resolves to household. |
| **Effects** | Create **member** with `role=member`; consume or mark invitation accepted. |
| **Rejects** | Invalid or expired invitation; user already member; invitation email mismatch (if enforced). |

### `LeaveHousehold`

| | |
| --- | --- |
| **Intent** | Remove the actor’s **membership** from a household. |
| **Actor** | Member of the household. |
| **Payload** | `household_id`. If actor is **owner** and other members exist: `successor_member_id` (nominated new **owner**). |
| **Effects** | If sole member: **deactivate** household and delete membership. If owner with others: set successor’s **role** to owner, then delete actor’s membership. If non-owner: delete membership. Then apply **primary household** rules (auto-select or require `SetPrimaryHousehold`). |
| **Rejects** | Owner leaving without `successor_member_id` when other members exist; successor not in household. |

### `SetPrimaryHousehold`

| | |
| --- | --- |
| **Intent** | Set which household opens first for the user. |
| **Actor** | Authenticated user. |
| **Payload** | `household_id` (must be a household the user belongs to). |
| **Effects** | Store single **primary household** for the user. |
| **Rejects** | User not a member of `household_id`. |

### `TransferHouseholdOwnership` (platform / account lifecycle)

| | |
| --- | --- |
| **Intent** | Satisfy “before user deactivation, transfer ownership” for each owned household. |
| **Actor** | System or privileged flow initiated by the user leaving the platform. |
| **Payload** | Per household: `household_id`, `successor_member_id` (or deactivate if no successor per domain). |
| **Effects** | Same ownership invariants as **LeaveHousehold** owner path; may **deactivate** household when no successor. |
| **Rejects** | Per domain: cannot deactivate owning user without resolving each household. |

---

## Repertoire (dishes and recipes)

### `CreateDish`

| | |
| --- | --- |
| **Intent** | Add a **dish** with a name and empty **recipe** (allowed). |
| **Actor** | Household member. |
| **Payload** | `household_id`, `name` (unique per household). |
| **Effects** | Create **dish** and **recipe** shell. |
| **Rejects** | Duplicate dish name in household. |

### `AddRecipeItem`

| | |
| --- | --- |
| **Intent** | Append a line to a dish’s **recipe**. |
| **Actor** | Household member. |
| **Payload** | `dish_id`, `ingredient_name`, optional `quantity`, optional `unit`. |
| **Effects** | Resolve or create **ingredient** by name (household-unique); create **recipe item**. |
| **Rejects** | Dish not in household; invalid quantity (must be positive if present). |

### `UpdateRecipeItem`

| | |
| --- | --- |
| **Intent** | Change ingredient reference / quantity / unit on a line. |
| **Actor** | Household member. |
| **Payload** | `recipe_item_id`, optional `ingredient_name`, optional `quantity`, optional `unit`. |
| **Effects** | Update line; if new ingredient name does not exist, create **ingredient**. |
| **Rejects** | Line not on a dish in actor’s household. |

### `RemoveRecipeItem`

| | |
| --- | --- |
| **Intent** | Delete a **recipe item** from a dish’s recipe. |
| **Actor** | Household member. |
| **Payload** | `recipe_item_id`. |
| **Effects** | Delete line (recipe may become empty; allowed). |
| **Rejects** | Line not in household scope. |

### `SetRecipeMethod`

| | |
| --- | --- |
| **Intent** | Set or clear the **method** text on the dish’s **recipe**. |
| **Actor** | Household member. |
| **Payload** | `dish_id`, optional `method` (null clears). |
| **Effects** | Update recipe **method**. |

### `SetRecipeUrl`

| | |
| --- | --- |
| **Intent** | Set or clear the recipe URL. |
| **Actor** | Household member. |
| **Payload** | `dish_id`, optional `url` (null clears). |
| **Effects** | Update recipe URL. |

### `RemoveDish`

| | |
| --- | --- |
| **Intent** | **Soft-delete** a dish and strip it from **menus** and **schedule**. |
| **Actor** | Household member (refine to owner-only in product if desired). |
| **Payload** | `dish_id`, `confirm_strip_menu_and_schedule` (boolean; required `true` when dish is referenced). |
| **Effects** | If not confirmed and dish is on menu/schedule: return “warning” without mutation (or use a two-step API). If confirmed or no references: remove dish from all **meals** on **menus** and **schedule**; **soft-delete** dish. |
| **Rejects** | Missing confirmation when references exist. |

---

## Schedule

### `ScheduleMeal`

| | |
| --- | --- |
| **Intent** | Plan a **dish** on a calendar date at a **mealtime** (create **day** / **meal** / **dish** as needed). |
| **Actor** | Household member. |
| **Payload** | `household_id`, calendar `date`, `mealtime`, `dish_name`, optional **`leftovers`** (default `false`). |
| **Effects** | Find or create **dish** by name; find or create **day**; find or create **meal** for mealtime; add dish to meal if not already present; set **leftovers** on the new meal–dish link. |
| **Rejects** | Dish already on that **meal** — message `'<dish-name> has already been added'`. |

### `UpdateScheduledMealDishLeftovers`

| | |
| --- | --- |
| **Intent** | Toggle **leftovers** on an existing **scheduled** meal–dish link (dish name and mealtime unchanged). |
| **Actor** | Household member. |
| **Payload** | Identifies the link (e.g. `scheduled_meal_dish_id`, or `meal_id` + `dish_id` in household scope), `leftovers` (boolean). |
| **Effects** | Update **leftovers** on the junction row. |
| **Rejects** | Link not in household; unknown ids. |

### `RemoveDishFromScheduledMeal`

| | |
| --- | --- |
| **Intent** | Remove a **dish** from a scheduled **meal**; collapse empty meal/day. |
| **Actor** | Household member. |
| **Payload** | `meal_id`, `dish_id` (or ids that locate meal + dish in household). |
| **Effects** | Remove dish from meal; if meal has no dishes, delete **meal**; if **day** has no meals, delete **day**. |
| **Rejects** | Meal or dish not in household; dish not on meal. |

---

## Menus

### `CreateMenu`

| | |
| --- | --- |
| **Intent** | Create a **menu** with *N* **menu days** and at least one **meal** per day. |
| **Actor** | Household member. |
| **Payload** | `household_id`, `name`, `day_count` (*N*), initial structure: ordered list of menu days, each with one or more **meals** (each meal: `mealtime`, ordered dish entries with `dish_id` and optional **`leftovers`** per dish, default `false`; no duplicate dish per meal). |
| **Effects** | Persist **menu**, **menu days**, **meals** with dish references and **leftovers** on each meal–dish link. |
| **Rejects** | Any menu day without a meal; duplicate mealtime on same menu day; duplicate dish in same meal; dish not in household. |

### `UpdateMenu`

| | |
| --- | --- |
| **Intent** | Rename menu, change *N*, add/remove/reorder **menu days** and **meals**; toggle **`leftovers`** per menu meal–dish link. |
| **Actor** | Household member. |
| **Payload** | `menu_id`, updated name/day_count/structure (same invariants as create, including **`leftovers`** per dish where the API exposes it). |
| **Effects** | Replace or patch per implementation; **schedule** is unchanged even if this menu was applied before. |
| **Rejects** | Same as `CreateMenu` invariants; menu not in household. |

### `ApplyMenuToSchedule`

| | |
| --- | --- |
| **Intent** | Copy **menu** blueprint onto concrete dates. |
| **Actor** | Household member. |
| **Payload** | `menu_id`, `start_date`, `overwrite_existing` (boolean; `false` may mean “abort if conflict” depending on API design). |
| **Effects** | Range: `start_date` .. `start_date + day_count - 1`. If existing **scheduled** **meals** in range and `overwrite_existing` is false: reject or return conflict without write. If overwriting or empty range: delete **meals** in range per domain rule, then copy each **menu day** *i* to calendar day *start_date + i* with the same meal structure (dish references and **`leftovers`** on each link). |
| **Rejects** | Conflict when not overwriting; invalid range; menu not in household. |

---

## Shopping lists

### `CreateShoppingList`

| | |
| --- | --- |
| **Intent** | Create an empty **shopping list** for the household. |
| **Actor** | Household member. |
| **Payload** | `household_id`, optional display `name` if product includes it. |
| **Effects** | New **shopping list**. |

### `AddShoppingListItem`

| | |
| --- | --- |
| **Intent** | Add a line or **merge** quantities with an existing line (same name + same **unit** semantics, including both having no unit if that is one combination). |
| **Actor** | Household member. |
| **Payload** | `shopping_list_id`, `name`, optional `quantity` (default **1** if omitted), optional `unit`. |
| **Effects** | New **shopping list item**, or update existing matching line’s **quantity** by addition. |
| **Rejects** | List not in household. |

### `UpdateShoppingListItem`

| | |
| --- | --- |
| **Intent** | Change **name**, **quantity**, or **unit** on a line. |
| **Actor** | Household member. |
| **Payload** | `shopping_list_item_id`, optional fields to change. |
| **Effects** | Update line; if edit creates a duplicate name+unit with another line, apply same **merge** rule or reject (product choice—domain implies merge on **add**; document your choice for **update**). |
| **Rejects** | Item not on a list in household. |

### `RemoveShoppingListItem`

| | |
| --- | --- |
| **Intent** | Delete one **shopping list item**. |
| **Actor** | Household member. |
| **Payload** | `shopping_list_item_id`. |
| **Effects** | Delete item. |
| **Rejects** | Item not in household scope. |

### `DeleteShoppingList`

| | |
| --- | --- |
| **Intent** | Delete a list and all its items. |
| **Actor** | Household member. |
| **Payload** | `shopping_list_id`. |
| **Effects** | Cascade delete **shopping list items**; delete list. |
| **Rejects** | List not in household. |

### `ImportScheduledMealsToShoppingList`

| | |
| --- | --- |
| **Intent** | Snapshot **recipe items** from scheduled **dishes** in a date range onto a list. |
| **Actor** | Household member. |
| **Payload** | `shopping_list_id`, `range_start`, `range_end` (inclusive per product definition). |
| **Effects** | For each scheduled **dish** occurrence in range, if **`leftovers`** is **true** for that link, **skip** it. Otherwise expand **recipe items** into **shopping list items** (ingredient name, quantity or **1**, unit optional); consolidate same name+**unit** by summing **quantities**. No durable link to **schedule** after import. |
| **Rejects** | List not in household; invalid date range. |

---

## Orchestration notes

| Command | Typical coordination |
| --- | --- |
| `ScheduleMeal` | May call `CreateDish` internally or share a domain service. |
| `UpdateScheduledMealDishLeftovers` | Updates only the meal–dish junction on the **schedule**. |
| `RemoveDish` | Touches **menu** and **schedule** aggregates before **dish** soft-delete. |
| `ApplyMenuToSchedule` | **Schedule** bulk replace for the date window + read **menu** (copy **leftovers** flags). |
| `ImportScheduledMealsToShoppingList` | Read **schedule** + **dish**/**recipe**; write **shopping list** (omit **leftovers** occurrences). |

See `documentation/aggregate-boundaries.md` for consistency boundaries.

---

## Summary index

| Name | Area |
| --- | --- |
| `CreateHousehold` | Household |
| `InviteMember` | Household |
| `AcceptInvitation` | Household |
| `LeaveHousehold` | Household |
| `SetPrimaryHousehold` | User preference |
| `TransferHouseholdOwnership` | Platform / household |
| `CreateDish` | Repertoire |
| `AddRecipeItem` | Repertoire |
| `UpdateRecipeItem` | Repertoire |
| `RemoveRecipeItem` | Repertoire |
| `SetRecipeMethod` | Repertoire |
| `SetRecipeUrl` | Repertoire |
| `RemoveDish` | Repertoire + menu + schedule |
| `ScheduleMeal` | Schedule (+ dish) |
| `UpdateScheduledMealDishLeftovers` | Schedule |
| `RemoveDishFromScheduledMeal` | Schedule |
| `CreateMenu` | Menu |
| `UpdateMenu` | Menu |
| `ApplyMenuToSchedule` | Menu + schedule |
| `CreateShoppingList` | Shopping list |
| `AddShoppingListItem` | Shopping list |
| `UpdateShoppingListItem` | Shopping list |
| `RemoveShoppingListItem` | Shopping list |
| `DeleteShoppingList` | Shopping list |
| `ImportScheduledMealsToShoppingList` | Schedule + shopping list |
