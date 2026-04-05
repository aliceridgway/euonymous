# Meal Planning App

This app helps busy people plan meals and generate shopping lists.

## In Scope

- Store recipes and shopping lists for dishes the household users know how to make.
- Schedule multiple dishes for a given day and mealtime.
- Create menus with pre-planned meals for an adjustable period measured in days (e.g. 7 days).
- Generate shopping lists based on the meals scheduled for a fixed time period.
- Manually edit shopping lists to include non-food items.

## Out of Scope
- Tracking household inventory
- Suggesting new recipes
- Tracking nutritional content
- Budgeting

## Core Questions the System Must Answer
- What are we going to eat this week?
- What do I need to buy from the supermarket?

## User Benefits
- Plan meals quickly with minimum cognitive load
- Reduced time required to order groceries
- Fewer trips to the supermarket

## Domain Concepts

### Ingredient
A food item, such as “red onion”, “chickpeas”, or “olive oil”.

### Recipe
A collection of RecipeItems, a method e.g. 'Boil pasta' and an optional link to the recipe website.

### RecipeItem
A line item of a recipe's ingredients list e.g "500g plain flour", "1/2 a red onion", "2 cans of chickpeas". Each recipe item contains one ingredient ('plain flour'), a quantity (500) and a unit (grams).

### Dish
A plate of food that one or more users in the household knows how to make e.g. 'Lasagna', 'Spaghetti Bolognese'. Each dish has a name and a recipe.

### Repertoire
The household's collection of dishes that can be added to the schedule.

### Meal
A meal has one or more dishes and a meal time. e.g. ['Lasagne', 'Garden Salad'] at 'Dinner'. A meal is not time-specific.

Each **dish on a meal** (on the **schedule** or on a **menu**) may be marked **leftovers**: when `true`, that occurrence is still planned for eating but its **recipe** ingredients are **not** counted toward the shopping list when importing from the schedule. The default is `leftovers=false`.

### Day
A day has a collection of meals for a specific date.

### Menu
A menu is a blueprint of planned meals over one or more days, which can be used to populate several days in the schedule in one operation.

### MenuDay
A MenuDay is one step in the menu's sequence (e.g. day 1 of 5). It is not tied to a calendar date. It stores the collection of meals that map to one calendar day when the menu is applied.

### Schedule
A schedule contains all scheduled meals.

### Shopping List
A collection of ShoppingListItems.

### Shopping List Item
Represents something the user needs to buy and how much.

## Value Objects
### Quantity
A positive floating number e.g. 0.5, 6.

### Unit
A meaningful but optional quantifier of ingredients. e.g. 'grams', 'cans', 'packs', 'kilos', 'oz', 'lb', 'tsp', 'tbsp'.

### Method
A textual set of instructions to prepare a dish.

### MealTime
A time to eat. E.g. 'Breakfast', 'Dinner'.


## Domain Map
```
Household (1)
├── name
├── Member (1..*)
|   ├── Role (1)
│   ├── User (1)
│
├── Invitation (0..*)
│    ├── email
│
├── Repertoire (1)
│   ├── Dish (0..*)
│       ├── Recipe (1)
│           ├── method (0..1)
│           ├── url (0..1)
│           ├── RecipeItem (0..*)
│               ├── Ingredient (1)
│               ├── quantity (0..1)
│               ├── unit (0..1)
│
├── Schedule (1)
│   ├── Day (0..*)
│       ├── Meal (1..*)
│           ├── Dish (1..*)  [each reference: leftovers (0..1), default false]
│           ├── mealtime (1)
│
├── Shopping List (0..*)
│   ├── ShoppingListItem (0..*)
│       ├── name (1)
│       ├── quantity (1)
│       ├── unit (0..1)
│
├── Menu (0..*)
│   ├── MenuDay (1..*)
│       ├── Meal (1..*)
│           ├── Dish (1..*)  [each reference: leftovers (0..1), default false]
│           ├── mealtime (1)
```

Capitalised nodes refer to entities. Nodes expressed in lowercase refer to value objects.

Edges from Meal to Dish are references to repertoire dishes. Scheduled and menu meals share the same Meal structure. Each such reference may store **`leftovers`** (boolean, default `false`).

Owner is derived: the household owner is the Member whose role = owner (exactly one); there is no separate stored Owner relationship or pointer.

## Business Rules

### Household ownership
A household must have one Owner. A household's owner is derived from its Members, where `role=owner`. A household must not have multiple owners.

A household's owner must be an active user. Prior to deactivating a user, ownership of all households the user owns must be transferred to another user. For each affected household, the user must nominate another household member. If a household doesn't have other members to transfer ownership to, then the household is deactivated.

A user can own multiple households.

A user can exist with 0 households.

For users who belong to multiple households, the user may select a preferred 'primary' household. When the user opens the app, they will see the schedule for their primary household first but will have the ability to view schedules for other households.

### Repertoire

A household must have a Repertoire but a Repertoire is allowed to not have any dishes.

Every dish must have a name and a recipe. The recipe may be empty.

Dish names must be unique to household.

Each RecipeItem must have an Ingredient. Quantities and units are optional.

### Schedule
A household must have a Schedule but the schedule is allowed to be empty.

A Day should have at least one meal. If the sole meal of a Day is deleted, then the Day should also be deleted. A schedule does not need to have a Day for every calendar day, only days where meals have been scheduled.

A Day must not have multiple meals with the same mealtime.

### Meals
- Meals can have multiple dishes. The same dish cannot appear more than once.
- Each dish reference on a scheduled meal or on a menu meal may have **`leftovers`** set to `true` or `false` (default `false`). When a **menu** is **applied** to the **schedule**, **`leftovers`** is copied onto the corresponding scheduled dish references.

### Menus
If a menu is applied to a schedule, then any existing scheduled meals within the apply range will be deleted.

A Menu must have at least one MenuDay and each MenuDay must have at least one meal.

### Ingredients
Ingredient names are unique to the household.

### Shopping Lists

A shopping list item must belong to a shopping list. If a shopping list is deleted, then all its items are also deleted.

If the user does not provide a quantity, then it should default to 1.

If a user attempts to add an item to the shopping list but the item's name/unit combination already exists on that list, then the quantity of the existing shopping list item with the name/unit combination shall be updated where the quantities of the two items are added together.

A shopping list may have multiple items of the same name as long as their units are different.

Users shall be able to import the RecipeItems for all scheduled meals in a date range into the ShoppingList. **Scheduled dish occurrences with `leftovers=true` are excluded:** their RecipeItems are not copied. Once that import has taken place, changes to the schedule within that date range will not affect the shopping list.

## Derived vs Stored Data

### Must be stored
- Days
- Dishes
- Households
- HouseholdMemberships
- Ingredients
- Meals
- Meal–dish link flags (**leftovers** on each scheduled and menu dish reference)
- Menus
- RecipeItems
- Shopping Lists
- Shopping List Items

### Could be derived
- Repertoire (Dishes could link directly to a household)
- Schedules (Days could link directly to a household)
- The duration of a menu

## User Stories

### Repertoire

**Users can create dishes**
- A user adds a dish to their repertoire providing just a dish name
- A user adds RecipeItems to the dish's recipe providing an ingredient name, quantity and unit. Ingredient names are then used to create Ingredient records.
- A user adds a method to the recipe
- A user adds a URL to the recipe

**Users can remove dishes**
- A user removes a dish from the repertoire
- If the dish belongs to a menu or is scheduled, then the user is presented with a warning.
- If the user chooses to continue, then the dish is removed from the menu and the schedule. The dish is then soft-deleted.

**Users can update recipes**
- A user can update the name, quantity and unit of RecipeItems on a Dish's recipe. If the new name is not an existing ingredient already, then a new ingredient by the supplied name will be created.


### Schedule

**Users can add meals**
- A user provides a dish name, a mealtime and a date. The user may set **leftovers** for that dish on the meal (default `false`).
- The system will look up the dish name in the Dish table. If a Dish record does not exist, it will create one.
- The system will then look for a Day with the date and create a new Day if required.
- The system will then look at the Meals assigned to a Day. If there isn't a Meal with the provided mealtime, then a new Meal record will be created and the dish will be added to the meal.
- If the Day does have a Meal record with the provided mealtime, it will check if the Dish already belongs to the Meal. If the Dish does not already belong to the meal, it will be added. If the dish does already belong to the meal, then the command will be rejected and the user will receive a message *'<dish-name> has already been added'*.

**Users can update leftovers on a scheduled meal**
- After a meal is on the schedule, the user may change **leftovers** for a dish on that meal between `true` and `false`. Dish name and mealtime are not changed by this action.

**Users can remove dishes from a meal**
- A user can remove dishes from a meal.
- The system will remove the dish from the meals.
- If dish was the only dish belonging to the meal, then the meal is deleted. If the meal was the only meal of the Day, then the Day is also deleted.

**Users can view the schedule**
- Meals are organised by date and then by mealtime.

### Menus

**Users can create menus**
- A user will provide a name e.g. 'Week 1' and an integer 'N' that represents the number of days. For example, the user provides '5' for a Monday to Friday plan.
- A user will add meals to each of the N days. When adding a dish to a meal, the user may set **leftovers** (default `false`).
- The user can save the menu as long as each day has at least one meal.

**Users can update menus**
- Users can change the number of days and they can add/remove meals to each day. They may also rename the menu.
- Users can also reorder the days of the menu.
- Users can toggle **leftovers** for any dish on any meal in the menu.
- The menu can be updated as long as each day has at least one meal.
- If the menu has been applied to a schedule, then the schedule will be unchanged even if the menu's meals have changed.

**Users can apply menus to the schedule**
- The user selects a menu and a starting date.
- The meals of the menu over duration N days are applied from the starting date, including each dish’s **leftovers** flag on the scheduled meal–dish links.
- The system will check the schedule for any meals already scheduled in the time period of starting_date + N days
- If there are existing meals scheduled, then the user will be given the choice 1. Overwrite the schedule or 2. cancel

### Shopping Lists

**Users can create shopping lists**
- The user can create a shopping list and manually add items by providing a name, an optional quantity and an optional unit
- Users can change the name, quantity and unit of any item. No further prompts are required.
- If the user adds an item with the same name/unit as another item, then the quantities of the two identical items are added.

**Users can import meals into shopping lists by providing a date range**
- The user can select a date range.
- The system identifies all the dishes that are scheduled in the supplied date range. A dish may appear more than once.
- For each **scheduled occurrence**, if **leftovers** is `true` for that dish on that meal, the system **skips** that occurrence (no RecipeItems from it are imported).
- For each remaining occurrence, the system looks at the RecipeItems for that dish's recipe.
- For each RecipeItem, a new ShoppingListItem is created. The name is copied from the RecipeItem's Ingredient's name. The quantity and the unit are copied from the RecipeItem.
- If the RecipeItem has no quantity, then a quantity of 1 will be used to create the ShoppingListItem.
- If the RecipeItem does not define a unit, then no unit will be set on the ShoppingListItem.
- Like-for-like items (same name, same unit) are consolidated by summing their quantities.


### Household Membership

**Household owners can invite members**
- A household owner can invite members by providing an email address.
- An email is sent to the email address with a link to the accept the invitation
- On click of the link, the recipient will need to login or create an account.
- Once the recipient becomes a registered user, they will be added to the household with `role=member`.

**Users can leave a household**
- A user can opt to leave a household
- On leaving the household, the system deletes the Member instance belonging to the user and the household.
- If the user is the household owner, then they must nominate a new owner from the list of household members before leaving the household. The nominated Member will have their role updated to `role=owner`.
- If the user is the sole member of the household, then the household is deactivated.
- If the user is a member of multiple other households and the household they just left was their primary household, then the user will be prompted to select a new primary household.
- If the user is a member of one other household, then that household will become their primary household.

**Users can view a list of households they are a member of**
- A user can view a list of households they are a member of. Deactivated households are not included in the list.

**User can change their primary household**
- A user can set a household to be their primary household. Only one household can be a primary.

**Users can create households**
- A user can create a new household by providing a name. The system will create a household and add the user to its members with a role of `owner`.