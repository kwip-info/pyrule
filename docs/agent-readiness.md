# Agent Readiness — Implementation Plan

This document lists the concrete changes needed so that an LLM agent can use
pyscoped-rules correctly on the first attempt, without reading source code to
recover from silent gaps.

---

## 1. Resolve the package name / import name split

**Problem:** The package installs as `pyscoped-rules` but imports as `pyrule`.
An agent that reads `pip install pyscoped-rules` and then writes
`from pyscoped_rules import ...` gets an ImportError with no clear hint.

**Fix:** Add a single prominent callout to the README immediately after the
install command:

```
> **Note:** Install as `pyscoped-rules`. Import as `pyrule`.
> `from pyrule import AuthorizationEngine, Matrix`
```

This is the single highest-impact change.

---

## 2. Add docstrings to the public API

**Problem:** Agents reading source signatures to understand parameters get
nothing from `AuthorizationEngine.__init__`, `check()`, `can()`, and
`require()`. They either hallucinate parameter semantics or fall back to the
docs — which they may not find.

**Fix:** Add short docstrings to:

- `AuthorizationEngine.__init__` — describe each provider parameter, what it
  receives, and what it must return.
- `check(actor, action, resource, *, scope, context)` — clarify that `scope`
  is the tenant/account, not the actor; that `resource` is the target object
  and is optional; that `context` is a free-form dict for rule predicates.
- `can()` — one line: "Returns True if check() would allow."
- `require()` — one line: "Raises PermissionDenied if check() would deny."

Keep them short. The goal is that `help(engine.check)` gives an agent enough
to call it correctly, not a tutorial.

---

## 3. Add a TypedDict for the matrix dict shape

**Problem:** The matrix schema is documented in `docs/schema.md` but agents
constructing a matrix from scratch have no in-code reference. The two errors
most likely to occur silently are:
- Using a dict instead of a list for `rules`
- Passing `UNLIMITED` (the Python object) instead of the string `"unlimited"`

**Fix:** Add a `MatrixDict` TypedDict (or a plain typed example) to `matrix.py`
or a new `_types.py`. Export it in `__init__.py`. This gives agents a checkable
shape and surfaces the `rules: list` constraint at the type level.

```python
class RuleDict(TypedDict, total=False):
    name: str
    action: str          # required
    require: Union[str, list[str]]
    deny_if: Union[str, list[str]]
    description: str
    metadata: dict

class MatrixDict(TypedDict, total=False):
    permissions: Union[list[str], dict[str, Any]]
    roles: dict[str, Any]
    plans: dict[str, Any]
    rules: list[RuleDict]   # list, not dict
```

---

## 4. Expand the pyscoped integration doc

**Problem:** `docs/pyscoped.md` describes the boundary philosophically but
gives no working code. An agent asked to wire the two libraries together would
have to infer the provider signatures from the engine source.

**Fix:** Replace the current content with a minimal but complete working
example that shows:
- How to call a hypothetical `pyscoped` session to get roles and plan
- How to pass those as provider callables
- A caching wrapper pattern (even a simple `functools.lru_cache` example)
- One protected FastAPI route as a concrete request lifecycle

This doc is the most likely thing an agent will be pointed at when asked to
integrate the two libraries.

---

## 5. Add provider caching guidance

**Problem:** The provider pattern calls role/plan/usage lookups on every
`check()`. In a web request context this means DB hits per authorization call.
There is no guidance anywhere on how to cache.

**Fix:** Add a short section to `docs/quickstart.md` or a new
`docs/providers.md` showing two patterns:

- Request-scoped caching: wrap providers with a simple dict memoized on
  `(actor_id, scope_id)` per request
- `functools.lru_cache` for read-heavy, low-churn data like plan definitions

---

## 6. Fix the README install command

**Problem:** The README shows `pip install -e .` (local checkout install).
There is no `pip install pyscoped-rules` anywhere in the docs despite the
package being live on PyPI.

**Fix:** Replace the install section with:

```bash
pip install pyscoped-rules
```

Keep the editable install as a secondary line for contributors.

---

## Priority order

| # | Change | Effort | Impact |
|---|--------|--------|--------|
| 1 | Package name callout in README | 5 min | Highest — prevents ImportError |
| 6 | Fix install command in README | 5 min | High — first thing agents read |
| 2 | Docstrings on public API | 1 hour | High — agent's first fallback |
| 3 | MatrixDict TypedDict | 1 hour | Medium — prevents schema errors |
| 4 | pyscoped integration doc | 2 hours | Medium — needed for combined usage |
| 5 | Provider caching guidance | 30 min | Low — correctness, not first-use |
