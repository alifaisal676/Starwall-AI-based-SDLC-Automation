# Practice task tracker

Tiny Node.js module (no dependencies, no framework) used to test AI coding agents.

## Commands
- Run all tests: `npm test` (Node's built-in test runner, all `test/**/*.test.js` files)

## Folder map
- `src/tasks.js`: the task store and all task operations (create, get, list, complete)
- `src/validation.js`: input checks (`requireText`). Put new validation helpers here.
- `src/errors.js`: `ValidationError` (bad input) and `NotFoundError` (unknown id). Reuse these; don't create new error classes.
- `test/`: one `*.test.js` file per source file, using `node:test` and `node:assert/strict`.

## Conventions
- Functions take one options object, e.g. `createTask({ title, assignee })`.
- Return copies (`{ ...task }`), never the stored object.
- Invalid input throws `ValidationError`; an unknown id throws `NotFoundError`.
- Every change comes with tests. Keep `npm test` green.
