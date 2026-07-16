# Spec: Filter Todos by Completion Status

## Objective

`GET /todos` currently always returns every stored Todo. Add an optional
`completed` query parameter so a caller can ask for only completed or only
incomplete Todos, without changing the existing no-parameter behavior.

User: any client of the Todo API (e.g. a frontend list view or a script)
that wants to show/count only completed or only pending Todos, instead of
fetching everything and filtering client-side.

Success looks like: `GET /todos?completed=true` and
`GET /todos?completed=false` each return the correctly filtered subset,
`GET /todos` (no param) is unchanged, and an unparseable `completed` value
is rejected with a clear validation error instead of being silently
ignored or silently treated as `false`.

## Tech Stack / Commands / Project Structure / Testing Strategy

This is a small addition to the existing project, not a new project. Use
the project-level definitions already in [`pyproject.toml`](../../pyproject.toml),
[`README.md`](../../README.md), and [`AGENTS.md`](../../AGENTS.md) — they are
not repeated here.

Relevant existing files for this feature:

- `src/todo_api/routers/todos.py` — defines `GET /todos` (`list_todos`).
- `src/todo_api/repository.py` — `InMemoryTodoRepository.list_all()` returns
  a snapshot in insertion order.
- `src/todo_api/models.py` — `Todo` model (`id`, `title`, `completed`).
- `tests/test_todos.py`, `tests/conftest.py` — existing Todo endpoint tests
  and the `client`/`repository` fixtures.

## Code Style

Follow the existing style in `src/todo_api/routers/todos.py`: typed
function signatures, a docstring with `Args:`/`Returns:`, and FastAPI's own
type-driven query-parameter validation rather than manual parsing. E.g. the
new parameter should be declared directly on `list_todos` as a typed,
optional argument (`bool | None`, default `None`) so FastAPI/Pydantic
handles parsing and rejection of invalid values the same way it already
does for the request body in `TodoCreate`.

## Behavior

### 1. No `completed` parameter

`GET /todos` behaves exactly as it does today: returns all stored Todos,
in the repository's insertion order. No response shape or status code
change.

### 2. `completed=true`

Returns only Todos whose `completed` field is `true`, preserving their
relative insertion order (i.e. the same order they'd appear in within the
unfiltered list — filtering removes non-matching items, it does not
reorder).

### 3. `completed=false`

Returns only Todos whose `completed` field is `false`, same ordering rule
as above.

### 4. No matching results

Returns `200 OK` with an empty JSON array `[]` — not `404`. "No Todos in
this state" is a normal, successful result, consistent with how an
unfiltered empty repository already returns `[]`.

### 5. Invalid `completed` value

Any value that isn't parseable as a boolean (e.g. `completed=maybe`,
`completed=2`, `completed=` with no value... note: an empty string is
also invalid) is rejected with `422 Unprocessable Entity` and FastAPI's
standard validation error body (the same envelope shape already produced
for invalid `POST /todos` bodies) — the request is never treated as
"unfiltered" or as `false`. This is the default behavior of declaring the
query parameter as `bool | None` and requires no custom validation code.

Accepted boolean spellings are whatever FastAPI/Pydantic accepts by
default for a `bool` query parameter (case-insensitive `true`/`false`,
`1`/`0`, `yes`/`no`, `on`/`off`). The spec does not restrict this further;
it only requires that *something* unparseable produces `422`, not a
silent fallback.

### 6. Result ordering

Filtering never changes ordering. Filtered results appear in the same
relative order as the current unfiltered `GET /todos` response
(repository insertion order) — only non-matching items are removed.

## Out of Scope

- Pagination (`limit`/`offset`/cursors) — not part of this change.
- Authentication/authorization — the API remains unauthenticated.
- Database persistence — storage stays the existing in-memory repository.
- Changes to the `Todo` / `TodoCreate` data model — no new fields.
- Any frontend/UI work — this is API-only.
- Filtering on fields other than `completed` (e.g. by title/text search).
- Combining `completed` with other future query parameters.

## Success Criteria

- `GET /todos` with no query string returns the same result as before this
  change (all Todos, insertion order, `200`).
- `GET /todos?completed=true` returns exactly the Todos with
  `completed: true`, in insertion order, `200`.
- `GET /todos?completed=false` returns exactly the Todos with
  `completed: false`, in insertion order, `200`.
- A `completed` filter with no matching Todos returns `200` and `[]`.
- An unparseable `completed` value returns `422` and does not return any
  Todo data.
- `uv run pytest` and `uv run ruff check .` both pass.

## Acceptance Scenarios

All scenarios extend `tests/test_todos.py`, reusing the existing `client`
fixture (seeded with `id=1` `"Already done"` `completed=True` and `id=2`
`"Still pending"` `completed=False`) unless noted otherwise.

1. **No parameter — unchanged behavior**
   `GET /todos` → `200`, body equals today's full list:
   `[{"id": 1, "title": "Already done", "completed": true}, {"id": 2, "title": "Still pending", "completed": false}]`.

2. **`completed=true` filters to completed only**
   `GET /todos?completed=true` → `200`,
   body `[{"id": 1, "title": "Already done", "completed": true}]`.

3. **`completed=false` filters to pending only**
   `GET /todos?completed=false` → `200`,
   body `[{"id": 2, "title": "Still pending", "completed": false}]`.

4. **No matches returns an empty list, not 404**
   Using a repository seeded with only completed Todos (e.g.
   `InMemoryTodoRepository([Todo(id=1, title="Done", completed=True)])`),
   `GET /todos?completed=false` → `200`, body `[]`.

5. **Invalid value is rejected**
   `GET /todos?completed=maybe` → `422`, response body is a FastAPI
   validation-error object (has a `detail` list); response body is not a
   Todo array and no todos data leaks through.

6. **Ordering is preserved under filtering**
   Using a repository seeded with three Todos where the two `completed:
   true` entries are not adjacent (e.g. `id=1 completed=True`,
   `id=2 completed=False`, `id=3 completed=True`),
   `GET /todos?completed=true` → `200`,
   body `[{"id": 1, ...}, {"id": 3, ...}]` in that order (matches
   insertion order, not reordered).

## Open Questions

None — behavior for every branch (missing param, true, false, no match,
invalid value, ordering) is fully specified above. If accepted, proceed
straight to writing the failing tests from the Acceptance Scenarios
before implementing.
