const test = require('node:test');
const assert = require('node:assert/strict');
const tasks = require('../src/tasks');
const { ValidationError, NotFoundError } = require('../src/errors');

test.beforeEach(() => tasks.reset());

test('createTask stores a trimmed title and defaults', () => {
  const t = tasks.createTask({ title: '  Write docs  ' });
  assert.equal(t.title, 'Write docs');
  assert.equal(t.status, 'open');
  assert.equal(t.assignee, null);
});

test('createTask rejects an empty title', () => {
  assert.throws(() => tasks.createTask({ title: '' }), ValidationError);
});

test('getTask throws NotFoundError for an unknown id', () => {
  assert.throws(() => tasks.getTask(99), NotFoundError);
});

test('listTasks filters by status and assignee', () => {
  tasks.createTask({ title: 'a', assignee: 'sara' });
  const b = tasks.createTask({ title: 'b', assignee: 'omar' });
  tasks.completeTask(b.id);
  assert.equal(tasks.listTasks({ status: 'done' }).length, 1);
  assert.equal(tasks.listTasks({ assignee: 'sara' }).length, 1);
});
