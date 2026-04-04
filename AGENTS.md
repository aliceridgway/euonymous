# Agent instructions — Euonymous

## What this project is

A **meal planning** app: households maintain a repertoire of dishes, schedule meals, build reusable menus, and generate shopping lists. The product goal is low cognitive load planning and fewer grocery trips.

## Source of truth

**Domain language, scope, aggregates, business rules, and user stories** live in:

`documentation/domain-definition.md`

When naming entities, fields, or behaviors in code, **match that document** (e.g. Dish vs Recipe, Menu vs MenuDay, how meals reference repertoire dishes). When behavior is ambiguous, **infer from the business rules and user stories** sections there—not from general meal-app assumptions.

**Explicitly out of scope** unless the user asks otherwise: inventory tracking, recipe suggestions, nutrition, budgeting (see *Out of Scope* in the domain doc).

## Repository layout

- `documentation/` — Product and agent docs (this file, domain definition).
- Application code, tests, and tooling are not present yet; **introduce a conventional layout** (e.g. `src/`, `tests/`) when implementation starts and mention it here.

## Conventions for implementation

- Prefer **household-scoped** uniqueness and rules as defined in the domain doc (dish names, ingredient names, schedule/meal constraints, shopping list merge rules).
- Respect **derived vs stored** modeling notes where they affect persistence design.
- **Destructive or security-sensitive changes** (data deletion, auth, migrations): summarize impact and align with the domain doc before assuming shortcuts.

## Secrets and safety

- Do not commit API keys, tokens, or production credentials. Use environment variables or local config excluded from version control.

## Updating this file

When the stack, folder layout, or run/test commands stabilize, add a short **Tech stack** and **How to run** section here so agents do not guess.

## Tech Stack

For all packages, use the latest stable version.

### Project-wide
- Docker 

### Backend
- Django
- django-environ
- Authentication using JSON web tokens. Store refresh tokens in a httpOnly cookie
- Serve requests from the front-end using Django REST Framework
- PostgresSQL for data persistence
- pytest + pytest-django
- factoryboy
- ruff for linting and formatting
- uv for package management

### Frontend
- React SPA
- Typescript
- Vite
- TanStack Query
- React Hook Form + Zod
- Tailwind

## Code Style (Backend)
Refer to `contributing/django-coding-charter.md` for style guidelines.

### Changes to documentation
When changes to any file in the `documentation` directory are made, then please add an entry to `documentation/CHANGELOG.md`. Include the prompt that triggered the change, the changed file, a timestamp and a short summary of the change.