# Guidelines for Generating Code in This Project

## 1. Architectural goal

Generate code using **Clean Architecture** principles within a Django application.

The code must keep a clear separation between:

* **Domain layer**: pure business rules and domain objects
* **Application layer**: use cases, commands, orchestration
* **Infrastructure layer**: Django ORM models, repository implementations, email providers, persistence concerns
* **Interface layer**: Django views, DRF views, serializers, forms, templates

The most important rule is:

> **Business rules must not depend on Django, the database, HTTP, or framework-specific details.**

---

## 2. General design principles

### 2.1 Prefer use-case-driven design

Generate code around **user actions and business use cases**, not around database tables alone.

Examples:

* `CreateHousehold`
* `AddDishToScheduledMeal`
* `RemoveDishFromMeal`
* `ApplyMenuToSchedule`
* `ImportScheduledMealsToShoppingList`

Each meaningful user action should usually map to a dedicated use case.

### 2.2 Keep business logic out of Django models

Do not place core business logic inside:

* Django model `save()`
* model `clean()`
* view functions
* serializers

Django models should mainly represent persistence structure and database constraints.

### 2.3 Prefer explicitness over magic

Generate code that is:

* clear
* explicit
* easy to trace
* easy to test

Avoid hidden side effects, implicit mutations, and clever abstractions.

### 2.4 Optimise for maintainability over brevity

Prefer code that is slightly more verbose but easier to understand and change later.

---

## 3. Required project structure

When generating code, place it into layers like this:

```text id="dd5c1t"
meal_planning/
    domain/
    application/
    infrastructure/
    interfaces/
```

Within those layers, use structures like:

```text id="bsp5lh"
domain/
    entities/
    value_objects/
    services/
    exceptions.py

application/
    commands/
    dto/
    use_cases/
    ports/

infrastructure/
    orm/
    repositories/
    services/
    mappers/

interfaces/
    api/
    web/
```

Do not collapse all concerns into one file unless specifically asked.

---

## 4. Domain layer rules

### 4.1 Domain code must be framework-independent

Code in the domain layer must not import:

* `django.*`
* DRF
* ORM models
* request/response objects

Use pure Python only.

### 4.2 Domain objects should model business concepts

Generate domain entities for concepts such as:

* Household
* Member
* Dish
* Recipe
* RecipeItem
* Day
* Meal
* Menu
* MenuDay
* ShoppingList
* ShoppingListItem

Generate value objects for concepts such as:

* Quantity
* Unit
* MealTime
* Method

### 4.3 Domain entities should enforce invariants

Put important business rules inside domain entities or domain services.

Examples:

* a Day cannot contain two Meals with the same mealtime
* a Meal cannot contain the same Dish twice
* a Menu must contain at least one MenuDay
* a ShoppingList should merge same name + unit items by summing quantity
* a Household must have exactly one owner

### 4.4 Prefer rich domain methods

Prefer methods like:

```python id="6gukbx"
day.add_dish_to_meal(mealtime, dish)
shopping_list.add_item(item)
household.transfer_ownership(from_user_id, to_user_id)
```

Avoid anemic domain models that are just bags of fields.

### 4.5 Use domain-specific exceptions

Raise business exceptions with names that reflect the domain.

Examples:

* `DishAlreadyInMealError`
* `DuplicateMealTimeError`
* `DuplicateDishNameError`
* `OwnerTransferRequiredError`

Do not raise generic `ValueError` when a more meaningful domain exception would improve clarity.

---

## 5. Application layer rules

### 5.1 Every write action should go through a use case

Mutating behaviour should be implemented in use case classes or functions in `application/use_cases/`.

A use case should:

* accept a command or input DTO
* load required entities/aggregates via repositories
* enforce permissions and business rules
* persist changes
* return a result DTO or structured response object

### 5.2 Use command objects instead of passing Django requests

Never pass `HttpRequest` or serializer instances into the domain or application layer.

Prefer immutable command objects:

```python id="9zn3hs"
@dataclass(frozen=True)
class AddDishToScheduledMealCommand:
    household_id: UUID
    actor_user_id: UUID
    date: date
    mealtime: str
    dish_name: str
```

### 5.3 Use explicit dependencies

A use case should receive its dependencies via constructor injection or function arguments.

Examples:

* repositories
* unit of work
* invitation sender
* clock
* ID generator

Do not instantiate repository implementations directly inside use cases.

### 5.4 Keep use cases thin but meaningful

Use cases should orchestrate domain behaviour, not contain low-level persistence code or HTTP formatting logic.

---

## 6. Ports and interfaces

### 6.1 Depend on abstractions inward

Application code must depend on repository/service interfaces, not concrete Django implementations.

Generate ports using `Protocol` or abstract base classes.

Examples:

* `HouseholdRepository`
* `DishRepository`
* `ScheduleRepository`
* `ShoppingListRepository`
* `InvitationSender`
* `UnitOfWork`

### 6.2 Repository interfaces should reflect business needs

Repository methods should be driven by use-case needs, not generic CRUD for its own sake.

Prefer:

* `get_household(household_id)`
* `get_day(household_id, date)`
* `get_dish_by_name(household_id, name)`

Avoid overusing generic methods like:

* `find_all()`
* `save_or_update()`
* `get_by_filters(**kwargs)`

unless specifically justified.

---

## 7. Infrastructure layer rules

### 7.1 Django ORM belongs in infrastructure

Django model classes must live in the infrastructure layer.

They represent persistence concerns, not the pure domain model.

### 7.2 Use ORM models to enforce database-level safety

Generate database constraints for invariants that must hold even under concurrency.

Examples:

* unique dish name per household
* unique ingredient name per household
* unique owner membership per household
* unique day per household/date
* unique meal per day/mealtime
* unique dish in meal
* unique member per household/user

### 7.3 Use mapping code between ORM and domain

When working with rich domain models, generate explicit mappers:

* ORM -> domain
* domain -> ORM

Do not let the domain layer import ORM classes.

### 7.4 Use transactions around complete business operations

Use transaction boundaries at the use-case/repository level, typically through a `UnitOfWork`.

For operations like applying a menu or importing shopping list items, treat the whole use case as atomic.

---

## 8. Interface layer rules

### 8.1 Views are adapters, not decision-makers

Django views or DRF views should:

* authenticate the user
* parse request data
* validate transport-level concerns
* build a command object
* invoke the use case
* translate the result into HTTP response format

They should not contain core business logic.

### 8.2 Serializers/forms validate transport, not domain policy

Use serializers/forms for:

* required fields
* types
* formats
* email shape
* URL shape
* date parsing

Do not put core business rules here if those rules must also hold outside HTTP entrypoints.

---

## 9. Modelling guidelines for this domain

### 9.1 Prefer stored entities where business lifecycle matters

Generate persisted models/entities for:

* Household
* Member
* Invitation
* Dish
* Recipe
* RecipeItem
* Ingredient
* Day
* Meal
* Menu
* MenuDay
* ShoppingList
* ShoppingListItem

### 9.2 Treat Repertoire and Schedule as derived concepts unless needed

Do not create separate persistence models for `Repertoire` or `Schedule` unless there is a strong reason.

Prefer:

* Repertoire = all active dishes for a household
* Schedule = all days for a household

### 9.3 Model aggregate boundaries thoughtfully

Prefer aggregate roots such as:

* `Household`
* `Dish`
* `Day`
* `Menu`
* `ShoppingList`

Generate behaviour through those roots where possible.

---

## 10. Business rule implementation guidance

When generating code, enforce these kinds of rules in the domain/application layer:

### Household

* exactly one owner per household
* owner must be an active user
* ownership must be transferred before owner leaves or is deactivated
* if sole member leaves, household becomes deactivated
* only one primary household per user

### Dishes and ingredients

* dish names unique per household
* ingredient names unique per household
* every dish has a recipe, though recipe may be empty

### Days and meals

* each day is unique per household/date
* a day must not have duplicate mealtimes
* a meal may have multiple dishes
* the same dish must not appear twice in the same meal
* deleting the sole meal deletes the day

### Menus

* menu must have at least one day
* each menu day must have at least one meal
* applying a menu overwrites schedule in the target range if confirmed
* later menu changes do not retroactively alter previously applied schedule

### Shopping lists

* item belongs to one shopping list
* if quantity omitted, default to 1
* same name + unit combination merges by summing quantity
* same name with different units may coexist
* import from schedule creates a snapshot, not a live sync

---

## 11. Code style expectations

### 11.1 Prefer small, focused files

Each file should generally have one clear responsibility.

### 11.2 Use type hints throughout

Add type hints to:

* function signatures
* dataclass fields
* return values
* repository interfaces

### 11.3 Use dataclasses where appropriate

Prefer `@dataclass(frozen=True)` for:

* commands
* DTOs
* value objects where immutability is appropriate

### 11.4 Name things in domain language

Prefer names from the business domain.

Good:

* `AddDishToScheduledMeal`
* `TransferHouseholdOwnership`
* `ImportScheduledMealsToShoppingList`

Avoid vague names like:

* `MealService`
* `Helper`
* `Manager`
* `Processor`

unless there is a very clear, narrow reason.

### 11.5 Avoid overly generic utility layers

Do not create abstraction layers that hide meaning.

Prefer business-specific code over generic “frameworks” inside the app.

---

## 12. Testing expectations

When generating code, also generate tests where appropriate.

### 12.1 Domain tests

Write pure unit tests for domain behaviour:

* duplicate mealtime rejected
* duplicate dish in meal rejected
* shopping list consolidation works
* owner transfer rules enforced

### 12.2 Use case tests

Mock repositories and external ports to test orchestration.

### 12.3 Integration tests

Use Django DB tests for:

* repository implementations
* ORM constraints
* transaction behaviour
* interface wiring

### 12.4 Prefer testing behaviour over implementation details

Tests should describe what the system must do, not how it happens internally.

---

## 13. What the LLM should avoid

Do not generate code that:

* couples domain logic tightly to Django ORM models
* passes `request` objects into use cases
* hides business rules inside serializers or views
* places core invariants only in frontend validation
* uses fat models as the only architectural pattern
* creates unnecessary generic base classes
* uses signals for core business workflows unless specifically requested
* stores derived data unless there is a strong justification
* introduces CQRS/event sourcing unless explicitly requested

Keep the solution **boring, explicit, and maintainable**.

---

## 14. Preferred implementation pattern for new features

When asked to implement a feature, follow this order:

1. identify the business use case
2. identify the aggregate/root entity involved
3. define or update command DTOs
4. define or update repository/service interfaces
5. implement domain behaviour
6. implement the application use case
7. implement Django repository/ORM details
8. implement the view/serializer/form adapter
9. add tests

---

## 15. Example instruction block for the LLM

You could give an LLM this shorter directive:

```text id="6dl94h"
Generate code for this Django project using Clean Architecture.

Rules:
- Keep domain logic framework-independent.
- Do not put core business rules in Django models, serializers, or views.
- Implement each user action as an explicit use case.
- Use command DTOs instead of passing request objects inward.
- Depend on repository/service interfaces in the application layer.
- Put Django ORM models and repository implementations in infrastructure.
- Use explicit mappers if needed between ORM and domain.
- Use transactions for complete business operations.
- Add type hints throughout.
- Use domain-specific names and exceptions.
- Add tests for domain logic, use cases, and integration points.
- Optimise for clarity and maintainability, not cleverness.
```

---

## 16. Even better: feature-level prompt template

For code generation, this prompt shape will usually work well:

```text id="nlh4br"
Implement the feature "<feature name>" in a Django project using Clean Architecture.

Context:
- Domain: meal planning app for households
- Architecture layers: domain, application, infrastructure, interfaces
- Domain and application layers must not depend on Django
- Use explicit use cases and repository interfaces
- Business rules must be enforced in domain/application and backed by DB constraints where appropriate

Please provide:
1. domain changes
2. application command/use case
3. repository interface changes
4. Django ORM/repository implementation
5. interface adapter example (view/serializer/form)
6. tests

Use clear, production-quality Python with type hints.
```

---

## 17. Final guidance

The most important thing for the LLM to understand is this:

> Generate code around **business actions and invariants**, not around Django models alone.

That single principle will usually keep the output much closer to the style you want.

I can also turn this into a **copy-paste master prompt** for Cursor/ChatGPT/Claude, written in a tighter format for repeated use.
