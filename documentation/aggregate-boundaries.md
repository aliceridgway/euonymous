# Aggregate boundaries

This document defines [DDD aggregates](https://www.martinfowler.com/bliki/DDD_Aggregate.html) for Euonymous: consistency boundaries, roots, and how aggregates reference each other. It aligns with `documentation/domain-definition.md` (entities, rules, and derived-vs-stored notes).

## Principles used here

- **One aggregate root** per cluster: external code loads and saves via the root; invariants hold within the boundary in one transactional unit where persistence requires it.
- **References across aggregates** are by identifier (e.g. dish id, ingredient id), not by embedding another root’s mutable graph.
- **Household** scopes uniqueness and visibility: dish names, ingredient names, and all listed data are household-scoped unless noted.

---

## 1. Household

**Root:** Household  

**Inside the boundary**

- Household (name, lifecycle such as active/deactivated per domain rules)
- Member (link to user, role; owner is derived: exactly one member with `role=owner` among active members)
- Invitation (email, acceptance workflow)

**Invariants (enforced here)**

- Exactly one owner among members (derived, not a separate stored pointer).
- Owner must be an active user; ownership transfer before owner deactivation; sole-member leave deactivates household.
- Invitations belong to this household.

**References out**

- User identity lives outside this bounded context (or a separate “identity” aggregate); Member stores a user reference.

**Notes**

- “Primary household” for a user is a user-level preference; model it on the user/account side or as a separate small concern, not as part of every Household load.

---

## 2. Ingredient

**Root:** Ingredient  

**Inside the boundary**

- Ingredient (household-scoped name; the domain’s Ingredient entity)

**Invariants**

- Ingredient names are unique per household.

**References out**

- Household (implicit or explicit foreign key).

**Why not inside Dish**

- Recipe items on different dishes share the same Ingredient rows when names match; uniqueness is household-wide. Keeping Ingredient as its own aggregate avoids locking unrelated dishes when resolving or renaming ingredients, while still enforcing uniqueness with a single aggregate transaction per ingredient create/rename (or explicit catalog rules).

---

## 3. Dish (repertoire item)

**Root:** Dish  

**Inside the boundary**

- Dish (name unique per household)
- Recipe (method, URL as value or small owned record)
- RecipeItem lines (quantity, unit value objects; reference to Ingredient by id)

**Invariants**

- Dish has a name and a recipe; recipe may be empty of lines but structure exists.
- Dish names unique within the household.
- Each RecipeItem references exactly one Ingredient; quantity and unit optional per domain rules.

**References out**

- Household
- Ingredient (by id)

**Cross-aggregate behavior**

- Soft-delete dish: application or domain service coordinates removal of dish id from Menus and Schedule (see below); the Dish aggregate handles its own soft-delete and recipe graph.

---

## 4. Schedule

**Root:** Schedule  

**Inside the boundary**

- Schedule (one per household in the domain map; may be modeled as household id + collection)
- Day (calendar date)
- Meal (mealtime value; collection of dish references)

**Invariants**

- No two meals on the same Day with the same MealTime.
- Same dish must not appear twice in one Meal.
- If the last dish is removed from a Meal, delete the Meal; if that was the last Meal on the Day, delete the Day.
- Days exist only for dates that have scheduled meals.

**References out**

- Household
- Dish (by id only; meals do not embed repertoire data)

**Cross-aggregate behavior**

- “Add meal” may create a Dish in the repertoire if the name is missing—that is two aggregates (or a domain service orchestrating Dish + Schedule).
- Applying a Menu overwrites a date range: coordinate with Menu application (delete/replace scheduled days in range in one schedule-focused transaction or explicit process).

---

## 5. Menu

**Root:** Menu  

**Inside the boundary**

- Menu (name, ordering of days)
- MenuDay (sequence index, not a calendar date)
- Meal (same structure as schedule meals: mealtime + dish references)

**Invariants**

- At least one MenuDay; each MenuDay has at least one Meal.
- Meal-level rules match schedule (no duplicate dish in a meal, etc., if the domain implies parity).

**References out**

- Household
- Dish (by id)

**Cross-aggregate behavior**

- Applying a menu to the schedule replaces scheduled content in the target range on the Schedule aggregate; updating a menu after apply does not change the schedule (no coupling required inside the Menu boundary).

---

## 6. Shopping list

**Root:** ShoppingList  

**Inside the boundary**

- ShoppingList
- ShoppingListItem (name, quantity, optional unit)

**Invariants**

- Items belong to one list; deleting a list deletes its items.
- Default quantity 1 when not provided.
- Same name + same unit on one list: merge by adding quantities (single item represents the merge).
- Same name with different units may coexist.

**References out**

- Household (and optionally a human-readable name or metadata for the list)

**Cross-aggregate behavior**

- Import from scheduled meals over a date range: read Schedule + Dish/Recipe/Ingredient (or a read model), write ShoppingListItems. After import, schedule changes do not affect the list (no ongoing reference from list items back to schedule).

---

## Summary table

| Aggregate root   | Main child entities / structures      | Primary references to other roots      |
|-----------------|----------------------------------------|----------------------------------------|
| Household       | Member, Invitation                     | User (external)                        |
| Ingredient      | —                                      | Household                              |
| Dish            | Recipe, RecipeItem                     | Household, Ingredient                  |
| Schedule        | Day, Meal                              | Household, Dish                        |
| Menu            | MenuDay, Meal                          | Household, Dish                        |
| ShoppingList    | ShoppingListItem                     | Household                              |

---

## Repertoire and schedule as “could be derived”

The domain doc notes Repertoire and Schedule *could* be derived (e.g. dishes and days keyed only by household). That is a **storage** shape choice: you can still treat **Dish** and **Schedule** as separate consistency boundaries in the model. Collapsing them into the Household aggregate would create a very large root and is usually avoided; prefer keeping Dish and Schedule as separate roots keyed by household.

---

## Application-level orchestration

Operations that touch multiple aggregates should use an application service (or domain service) without breaking invariants inside each root:

- Create household + initial owner member.
- Add meal by dish name: resolve or create Dish, then add Meal to Schedule.
- Soft-delete dish: remove references from Schedule and Menu (or mark stale), then soft-delete Dish.
- Apply menu: clear schedule segment, copy menu meals as schedule days/meals.
- Import schedule to shopping list: snapshot recipe lines into ShoppingList items.

Use **domain events** or **outbox** later if you need asynchronous reactions; the domain rules above stay the same.
