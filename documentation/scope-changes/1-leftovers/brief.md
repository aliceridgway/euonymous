# Scope Change: Leftovers

As a user who cooks meals with leftovers to eat on a different day, I want to be able to add the same dish for multiple meals without duplicating the ingredients on the shopping list.

## Rules
- A user shall be able to set `leftovers=true` against any dish on a meal
- When importing ShoppingListItems from the schedule, the system shall not copy RecipeItems any meal-dish that has `leftovers=true`.

## Affected workflows

**Adding a meal**
The AddMeal form on the household detail page shall include a checkbox to toggle `leftovers`.

**Updating a meal**
- Users shall now be able to edit a meal after it has been added to the schedule.
- For now, the dish name and the mealtime of a meal will not be editable.
- The user shall be able to set `leftovers` to `true` or `false`.

**Creating a menu**
- When adding dishes to a Meal of a MenuDay, users will be presented with a checkbox labelled `leftovers`. If checked, the dish of the meal will have `leftovers=true` set.

**Editing Menus**
- A user will be able to edit any dish of any meal to toggle the value of `leftovers`.

**Applying a menu**
- When the menu is applied, the value of `leftovers` shall be copied onto scheduled meals.

## UI
- The schedule should show that the row is leftovers using a badge

## Migration
- For existing scheduled and menu meal-dish rows, then a default value `leftovers=false` shall be applied.