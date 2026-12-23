const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const tasks = require(path.resolve('src/tasks'));
const { NotFoundError } = require(path.resolve('src/errors'));

test.beforeEach(() => tasks.reset());
test('completeTask throws NotFoundError for an unknown id', () => {
  assert.throws(() => tasks.completeTask(42), NotFoundError);
});
test('completing twice keeps it done and returns it', () => {
  const t = tasks.createTask({ title: 'a' });
  tasks.completeTask(t.id);
  const again = tasks.completeTask(t.id);
  assert.equal(again.status, 'done');
  assert.equal(again.id, t.id);
});
test('completeTask returns a copy, not the stored object', () => {
  const t = tasks.createTask({ title: 'a' });
  const done = tasks.completeTask(t.id);
  done.status = 'changed';
  assert.equal(tasks.getTask(t.id).status, 'done');
});
