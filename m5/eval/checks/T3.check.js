const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const tasks = require(path.resolve('src/tasks'));
const { ValidationError, NotFoundError } = require(path.resolve('src/errors'));

test.beforeEach(() => tasks.reset());
test('priority defaults to medium and is validated', () => {
  assert.equal(tasks.createTask({ title: 'a' }).priority, 'medium');
  assert.equal(tasks.createTask({ title: 'b', priority: 'high' }).priority, 'high');
  for (const bad of ['urgent', 'HIGH', '', 3]) {
    assert.throws(() => tasks.createTask({ title: 'x', priority: bad }), ValidationError, String(bad));
  }
});
test('setPriority updates, validates and rejects unknown ids', () => {
  const t = tasks.createTask({ title: 'a' });
  assert.equal(tasks.setPriority(t.id, 'low').priority, 'low');
  assert.equal(tasks.getTask(t.id).priority, 'low');
  assert.throws(() => tasks.setPriority(t.id, 'nope'), ValidationError);
  assert.throws(() => tasks.setPriority(99, 'low'), NotFoundError);
});
test('sort by priority is high, medium, low and stable', () => {
  tasks.createTask({ title: 'm1' });
  tasks.createTask({ title: 'l1', priority: 'low' });
  tasks.createTask({ title: 'h1', priority: 'high' });
  tasks.createTask({ title: 'm2' });
  tasks.createTask({ title: 'h2', priority: 'high' });
  assert.deepEqual(tasks.listTasks({ sort: 'priority' }).map((t) => t.title), ['h1', 'h2', 'm1', 'm2', 'l1']);
  assert.deepEqual(tasks.listTasks().map((t) => t.title), ['m1', 'l1', 'h1', 'm2', 'h2']);
});
