# Documentation changelog

Edits to files in `documentation/` are logged here (see `AGENTS.md`).

---

## 2026-04-06 (Docs — Phase 8 EC2 deployment notes)

| Field | Details |
| --- | --- |
| **Files** | `documentation/implementation-plan.md` |
| **Prompt** | Update Phase 8 to consider deployment to EC2; use WhiteNoise and Gunicorn. |
| **Summary** | Expanded **Phase 8** into an EC2 deploy checklist (Gunicorn + systemd, WhiteNoise static strategy + collectstatic, nginx TLS reverse proxy, RDS env guidance, CORS/CSRF/cookie flags for S3/CloudFront frontend, logging and health checks). |

---

## 2026-04-06 (Docs — Phase 8 implementation plan)

| Field | Details |
| --- | --- |
| **Files** | `documentation/implementation-plan/phase-8/phase-8.md` |
| **Prompt** | Create an implementation plan for Phase 8 and write to `documentation/implementation-plan/phase-8/phase-8.md`. |
| **Summary** | Added an actionable Phase 8 plan (Gunicorn + systemd, WhiteNoise static, nginx TLS reverse proxy, env/settings, release steps, verification checklist for CloudFront SPA + EC2 API + RDS). |

---

## 2026-04-06 (Phase 8 implemented — EC2 hardening)

| Field | Details |
| --- | --- |
| **Files** | `backend/config/settings.py`, `backend/config/gunicorn.conf.py`, `backend/pyproject.toml`, `ops/**`, `documentation/implementation-plan/phase-8/summary.md` |
| **Prompt** | Implement `documentation/implementation-plan/phase-8/phase-8.md` and write a summary. |
| **Summary** | Added **Gunicorn** + **WhiteNoise**, production guards and proxy/static/security settings, plus EC2 ops templates (systemd unit, nginx TLS reverse proxy + basic rate limiting, env template, release checklist). Verified `collectstatic`, `pytest`, and `ruff`. |

## 2026-04-05 (Implementation — leftovers on schedule, menus, import)

| Field | Details |
| --- | --- |
| **Files** | `backend/meal_planning/**` (migration `0007`, ORM, DTOs, schedule/menu/shopping use cases, repositories, API serializers/views/urls, tests), `frontend/openapi.json`, `frontend/src/api/generated/schema.d.ts`, `frontend/src/pages/{SchedulePage,MenusPage,MenuDetailPage}.tsx`, `AGENTS.md` |
| **Prompt** | Implement `documentation/scope-changes/1-leftovers/plan.md`. |
| **Summary** | Added boolean **`leftovers`** on **`ScheduledMealDish`** and **`MenuMealDish`**; schedule **GET** exposes **`scheduled_meal_dish_id`** and **`leftovers`**; **POST** add-meal accepts optional **`leftovers`**; **PATCH** `.../schedule/meal-dishes/<id>/`; menus accept **`dish_ids`** *or* **`dishes`** `{ dish_id, leftovers? }`; apply copies **`leftovers`**; shopping **import-schedule** skips leftovers occurrences; SPA checkboxes, badge, and PATCH toggle. OpenAPI + codegen refreshed. |

---

## 2026-04-05 (Scope change — leftovers plan and domain docs)

| Field | Details |
| --- | --- |
| **Files** | `documentation/scope-changes/1-leftovers/plan.md`, `documentation/domain-definition.md`, `documentation/commands.md`, `documentation/glossary.md`, `documentation/workflows.md` |
| **Prompt** | Create an implementation plan from `scope-changes/1-leftovers/brief.md` and write to `plan.md`; update commands, domain-definition, glossary, and workflows to include leftovers. |
| **Summary** | Added **plan.md** (data model on `ScheduledMealDish` / `MenuMealDish`, API, import skip rule, frontend, tests, checklist). Domain: **leftovers** on meal–dish links, map notes, shopping import exclusion, apply-menu copy, user stories. Commands: `ScheduleMeal`, `UpdateScheduledMealDishLeftovers`, menu/import/apply updates. Glossary: **Leftovers (flag)** and related cross-refs. Workflows: add/edit schedule, menu, apply, import, schedule badge. |

---

## 2026-04-05 (Design change — schedule date formatting plan)

| Field | Details |
| --- | --- |
| **File** | `documentation/design-changes/schedule-date-formatting.md` |
| **Prompt** | Write a plan to fulfil the brief and write a summary to the Plan section. |
| **Summary** | Filled **Plan** with summary, current/target behaviour, implementation steps (local-date parsing, English ordinals, `Intl` + `en-GB`, `SchedulePage` heading only), verification, scope, and optional a11y/tests. |

---

## 2026-04-05 (Bug fix implemented — applying menus / schedule default range)

| Field | Details |
| --- | --- |
| **Files** | `documentation/bugs/phase-7/applying-menus.md` |
| **Prompt** | Implement the fix |
| **Summary** | Bug doc **Status**: schedule default range fix shipped in SPA (`SchedulePage` forward-looking week, local date helpers); optional-hardening note updated. |

---

## 2026-04-05 (Bug fix plan — applying menus)

| Field | Details |
| --- | --- |
| **File** | `documentation/bugs/phase-7/applying-menus.md` |
| **Prompt** | Write a plan to fix the bug and write results to the 'Fix Plan' section. |
| **Summary** | Added **Fix Plan**: default Schedule range forward-looking (today…today+6), align add-meal default date; optional apply→schedule query params and local-date helper; MenusPage multi-day as follow-up; verification and changelog note on implementation. |

---

## 2026-04-05 (Bug investigation — applying menus)

| Field | Details |
| --- | --- |
| **File** | `documentation/bugs/phase-7/applying-menus.md` |
| **Prompt** | Please investigate this bug and write a summary to the `## Investigation` section of the attached file. |
| **Summary** | Documented root cause: schedule page default date range is backward-looking (7 days through today) while menu apply writes forward from start date, so only the first applied day appears; noted backend apply is correct, menus list creates one day only, and apply uses persisted menu. |

---

## 2026-04-05 (Phase 7 implementation summary)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-7/summary.md` |
| **Prompt** | Implement `documentation/implementation-plan/phase-7/phase-7.md`. On completion, write a summary to `documentation/implementation-plan/phase-7/summary.md` |
| **Summary** | New Phase 7 implementation summary: backend drf-spectacular + `openapi_schema` serializers + `extend_schema` on v1 API views; schema smoke test; committed `frontend/openapi.json` + `openapi-typescript` / `npm run codegen:api`; SPA routes and pages (auth, households hub, schedule, repertoire, menus apply/overwrite, shopping import); `AGENTS.md` OpenAPI/runbook updates. |

---

## 2026-04-05 (Phase 7 scope — OpenAPI)

| Field | Details |
| --- | --- |
| **Files** | `documentation/implementation-plan/phase-7/phase-7.md`, `documentation/implementation-plan.md`, `documentation/implementation-plan/phase-6/phase-6.md`, `documentation/implementation-plan/phase-6/summary.md` |
| **Prompt** | Can we change the scope of Phase 7 to include drf-spectacular / OpenAPI codegen? |
| **Summary** | Phase 7 now **includes** drf-spectacular + SPA OpenAPI codegen: goal/exit criteria (items 10–11), new §2.4 backend+frontend pipeline and renumbered §2.5 household switcher; removed from “out of scope”; implementation order starts with schema+codegen; verification adds schema/codegen checks; parent plan Phase 7 table gains OpenAPI row and deferral bullet for OpenAPI removed; Phase 6 handoff and Phase 6 summary note Phase 7 schema work. |

---

## 2026-04-05 (Phase 7 plan)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-7/phase-7.md` |
| **Prompt** | Please write an implementation plan for Phase 7. Write the result to `documentation/implementation-plan/phase-7/phase-7.md` |
| **Summary** | New Phase 7 doc: frontend product slices against Phases 1–6 APIs — app shell (routing, household context, primary/switcher), auth/register optional, repertoire/schedule/menus/shopping-list UIs with domain-aligned flows (remove-dish confirmation, menu apply overwrite, schedule duplicate message, shopping merge/import snapshot copy), owner invite + leave/primary prompts; foundations (TanStack Query keys, RHF+Zod, mutation invalidation); out of scope (Phase 8, OpenAPI optional); implementation order and verification checklist; handoff to Phase 8. |

---

## 2026-04-05 (Phase 6 implementation summary)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-6/summary.md` |
| **Prompt** | write this summary to `documentation/implementation-plan/phase-6/summary.md` |
| **Summary** | New Phase 6 implementation summary: mirrors Phase 5 summary structure; documents ORM (`ShoppingList`, `ShoppingListItem`), migration `0006_shopping_lists`, domain normalisation, DTOs/port/repo/use cases, shared `validate_inclusive_date_range`, repertoire `recipe_lines_by_dish_id`, API routes/serializers/views, factories and tests, docs/ops, checklist vs plan; links to `phase-6.md`, Phase 5 summary, and `AGENTS.md`. |

---

## 2026-04-05 (Phase 6 — AGENTS)

| Field | Details |
| --- | --- |
| **File** | `AGENTS.md` (repository root) |
| **Prompt** | `@phase-6.md Implement this` |
| **Summary** | Documented Phase 6 shopping list API: list/create, detail/rename/delete, add item (merge, default quantity), patch/delete item at `.../shopping-list-items/<uuid>/`, import from schedule (snapshot, merge semantics, 366-day cap, non-idempotent). |

---

## 2026-04-05 (Phase 6 plan)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-6/phase-6.md` |
| **Prompt** | Write an implementation plan for Phase 6 and write it to `documentation/implementation-plan/phase-6/phase-6.md` |
| **Summary** | New Phase 6 doc: shopping list aggregate (`ShoppingList`, `ShoppingListItem`), merge key (name trim + unit bucket including null/empty), commands (`CreateShoppingList` through `ImportScheduledMealsToShoppingList`), snapshot import from schedule via `ScheduleRepositoryPort` + recipe expansion per dish occurrence, consolidation with existing lines, update-merge policy, suggested DRF routes, ports/repos, testing/factories, verification checklist, handoff to Phase 7; references parent plan, Phases 3–5, domain/commands/workflows/aggregates, schedule port/DTOs, charter, `AGENTS.md`. |

---

## 2026-04-05 (Phase 5 implementation summary)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-5/summary.md` |
| **Prompt** | write this response to `documentation/implentation-plan/phase-5/summary.md` |
| **Summary** | New Phase 5 implementation summary: mirrors Phase 4 summary structure; documents ORM (`Menu`, `MenuDay`, `MenuMeal`, `MenuMealDish`), migration `0005_menu`, domain `ApplyMenuRangeNotEmpty`, repertoire `assert_active_dishes_in_household`, schedule range port methods, menu DTOs/port/repo/use cases, `DjangoMenuDishReferencesPort`, API routes/serializers/views, factories and `test_menu_api`, docs/ops, checklist vs plan; links to `../phase-5.md`, Phase 4 summary, and `AGENTS.md`. Path uses **`implementation-plan`** (correct spelling). |

---

## 2026-04-05 (Phase 5 menus — AGENTS)

| Field | Details |
| --- | --- |
| **File** | `AGENTS.md` (repository root) |
| **Prompt** | Implement `@documentation/implementation-plan/phase-5.md` |
| **Summary** | Documented Phase 5 menu API: `GET/POST .../menus/`, `GET/PATCH .../menus/<id>/`, `POST .../menus/<id>/apply/` (overwrite vs `apply_menu_range_not_empty`); PATCH semantics (`name` / full `days` replace, reorder); `RemoveDish` strips real menu references. |

---

## 2026-04-05 (Phase 5 plan)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-5.md` |
| **Prompt** | Please create an implementation plan for Phase 5 and write the result to `documentation/implementation-plan/phase-5.md`. |
| **Summary** | New Phase 5 doc: menu aggregate (`Menu`, `MenuDay`, `MenuMeal`, `MenuMealDish`) mirroring schedule invariants; `CreateMenu`, `UpdateMenu`, `ApplyMenuToSchedule` (overwrite vs conflict); extend schedule repository for range clear + conflict check; real `MenuDishReferencesPort` + `RemoveDish` wiring; cascade strip policy for empty menu meals/days/menus; suggested DRF routes (list/detail/create/patch/apply); testing and factories; handoff to Phase 6; references to parent plan, Phases 3–4, domain/commands/workflows/aggregates, charter, AGENTS, schedule port, and `MenuDishReferencesPort`. |

---

## 2026-04-04 (Phase 4 implementation summary)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-4/summary.md` |
| **Prompt** | Please create a summary of Phase 4. Write the result to `documentation/implementation-plan/phase-4/summary.md`. |
| **Summary** | New Phase 4 implementation summary: ORM (`ScheduledDay`, `ScheduledMeal`, `ScheduledMealDish`) + migration `0004_schedule`; domain error `DuplicateDishOnMeal`; repertoire `get_or_create_active_dish_by_name`; schedule port/repo/use cases; `DjangoScheduleDishReferencesPort` and `RemoveDish` wiring; DRF schedule routes and serializers; factories and `test_schedule_api`; pointers to `AGENTS.md`, plan checklist, and Phase 3 summary. |

---

## 2026-04-04 (Phase 4 schedule — AGENTS)

| Field | Details |
| --- | --- |
| **File** | `AGENTS.md` (repository root) |
| **Prompt** | `@phase-4.md implement this` |
| **Summary** | Documented Phase 4 schedule API: `GET /schedule/` (inclusive date range, nested days/meals/dishes, mealtime ordering note), `POST /schedule/meals/` (`date`, `mealtime`, `dish_name`, duplicate-dish error), `DELETE .../schedule/meals/<meal_id>/dishes/<dish_id>/`; clarified `RemoveDish` uses real schedule references while menus remain Phase 5 stub. |

---

## 2026-04-04 (Phase 4 plan)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-4/phase-4.md` |
| **Prompt** | Create an Implementation plan for Phase 4. Write the result to `documentation/implementation-plan/phase-4/phase-4.md`. |
| **Summary** | New Phase 4 doc: schedule aggregate (`ScheduledDay`, `ScheduledMeal`, meal–dish links); invariants and indexes; `ScheduleMeal` (dish-by-name + shared create path) and `RemoveDishFromScheduledMeal` with cascade; real `ScheduleDishReferencesPort` replacing stub for `RemoveDish`; suggested DRF routes (range GET, add/remove); testing and factories; handoff to Phases 5–6; references to parent plan, Phase 3, domain/commands/workflows/aggregates, charter, AGENTS, and `dish_references` port. |

---

## 2026-04-04 (Phase 3 implementation summary)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-3/summary.md`, `documentation/implementation-plan/phase-3/phase-3.md` |
| **Prompt** | add the summary |
| **Summary** | New Phase 3 implementation summary: ORM (Ingredient, Dish soft-delete, Recipe, RecipeItem) + migration `0003_repertoire`; domain quantity + errors; repertoire DTOs, repository port, schedule/menu reference ports and stubs; `DjangoRepertoireRepository` and `repertoire` use cases; DRF `dish_views` + serializers + URLs; admin registrations; factories and `test_repertoire_api` (HTTP + fake-port `RemoveDish` tests); pointers to `AGENTS.md` Phase 3 routes; checklist vs plan and references to phase-3 plan and Phase 2 summary. Phase 3 plan References section now links to the summary. |

---

## 2026-04-04 (Phase 3 plan)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-3/phase-3.md` |
| **Prompt** | Write an implementation plan for Phase 3 and write the result to `documentation/implementation-plan/phase-3/phase-3.md`. |
| **Summary** | New Phase 3 doc: repertoire (Ingredient, Dish, Recipe, RecipeItem); soft-delete and partial unique constraints; use cases aligned with `commands.md`; `RemoveDish` confirmation with ports and Phase 4–5 stubs; suggested DRF routes; testing and factories; handoff notes; references to parent plan, Phase 2, domain/aggregate docs, charter, AGENTS. |

---

## 2026-04-04 (Phase 2 plan)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-2/phase-2.md` |
| **Prompt** | Please write an implementation plan for Phase 2 and write it to `documentation/implementation-plan/phase-2/phase-2.md`. |
| **Summary** | New Phase 2 doc: household aggregate (Household, Member, Invitation, primary household on User); domain rules and modeling notes; use cases aligned with `commands.md`; DRF routes, permissions, serializers; email/invite links; pytest/factories; minimal frontend slice; suggested order and verification checklist; references to parent plan, Phase 1, domain/aggregate docs, charter, AGENTS. |

---

## 2026-04-04 (Phase 2 implementation summary)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-2/summary.md` |
| **Prompt** | Please write a summary of actions taken to `documentation/implementation-plan/phase-2/summary.md`. |
| **Summary** | New Phase 2 implementation summary: ORM (Household, Member, Invitation, `User.primary_household`) + migration; settings for invites/email; domain errors, DTOs, port, use cases, `DjangoHouseholdRepository`; DRF household + invitation + leave + extended `GET`/`PATCH` `/me/`; `domain_errors`; admin; factories and `test_household_api`; frontend router, `InvitePage`, `HouseholdsPanel`, register in AuthContext, Zod schemas; pointers to AGENTS/`.env.example`; plan checklist vs scope; references to phase-2 plan and Phase 1 summary. |

---

## 2026-04-04 (Phase 1 implementation summary)

| Field | Details |
| --- | --- |
| **File** | `documentation/phase-1/summary.md` |
| **Prompt** | Please write a summary of what you did for phase-1 and write it to `Documentation/phase-1/summary.md`. |
| **Summary** | New Phase 1 implementation summary: custom email user + migrations/admin; SimpleJWT with rotation/blacklist; httpOnly refresh cookie views and `/api/v1/` auth + `/me/`; CORS/cookie env vars; `settings_test` + pytest + `UserFactory`; frontend API client (memory token, credentials, single 401→refresh retry), AuthContext, login UI, Zod schemas; AGENTS/`.env.example` notes; operational Postgres prerequisite for migrate; references to phase-1 plan and Phase 0 summary. |

---

## 2026-04-04 (Phase 1 plan)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-1/phase-1.md` |
| **Prompt** | Please write an implementation plan for Phase 1 and write the results to `documentation/implementation-plan/phase-1/phase-1.md`. |
| **Summary** | New Phase 1 doc: goal and exit criteria; user model and migrations; SimpleJWT + httpOnly refresh cookie, CORS/credentials, rotation/blacklist; DRF endpoints (register/login/refresh/logout/me); optional use-case note; pytest + UserFactory; frontend client, token storage, TanStack Query 401→refresh; security/production notes; implementation order and verification checklist; references to parent plan, Phase 0, domain doc, charter, AGENTS. |

---

## 2026-04-04 (Phase 0 implementation summary)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-0/summary.md` |
| **Prompt** | Please write a summary of what you have done to `documentation/implementation-plan/phase-0/summary.md`. |
| **Summary** | New summary of completed Phase 0 work: Compose/`.env`/ignore files and port 5433 rationale; backend uv/Django/environ/Postgres, `meal_planning` skeleton and ORM app, health URL, ruff/pytest/factory stub layout; frontend Vite 5/React 18/Tailwind 3 stack and stub page; Dockerfiles and AGENTS updates; explicit list of optional items not implemented (Mailpit, CI). |

---

## 2026-04-04 (Phase 0 plan)

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan/phase-0.md` |
| **Prompt** | Create an implementation plan for Phase 0 of `documentation/implementation-plan.md`; write it to `documentation/implementation-plan/phase-0.md`. |
| **Summary** | New detailed Phase 0 doc: goal, exit criteria, out-of-scope; ordered work for repo layout, uv/Django/environ/Postgres, `meal_planning` charter skeleton, ruff/pytest-django/Factory Boy, Vite React TS stack with stub page, Compose Postgres (+ optional mail), Dockerfiles and `.dockerignore`, suggested task order, verification checklist, and references. |

---

## 2026-04-04

| Field | Details |
| --- | --- |
| **File** | `documentation/implementation-plan.md` |
| **Prompt** | Update `documentation/implementation-plan.md` to use Docker. |
| **Summary** | Docker is first-class: intro and repo layout include Compose and backend/frontend Dockerfiles; new **Docker** section (local Postgres/Mailpit, `DATABASE_URL` host vs container, Dockerfiles, `.dockerignore`, CI builds, production images); cross-cutting foundations use Compose for local Postgres; Phase 0 adds Compose and Dockerfile deliverables with compose-up exit criteria; Phase 8 deployment covers container registry, migrations, and static assets; documentation maintenance asks **How to run** in `AGENTS.md` to include `docker compose`. |
