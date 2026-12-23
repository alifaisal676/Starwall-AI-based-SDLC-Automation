// Hidden check for T1 (due date + overdue filter). Run from the repo root: node --test <this file>
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const tasks = require(path.resolve('src/tasks'));
const { ValidationError } = require(path.resolve('src/errors'));

const day = (offset) => new Date(Date.now() + offset * 86400000).toISOString().slice(0, 10);
test.beforeEach(() => tasks.reset());

test('dueDate is optional and stored', () => {
  assert.equal(tasks.createTask({ title: 'a' }).dueDate, null);
  assert.equal(tasks.createTask({ title: 'b', dueDate: '2030-01-31' }).dueDate, '2030-01-31');
});
test('invalid dueDate values are rejected', () => {
  for (const bad of ['2030-13-01', '2030-02-30', '31-01-2030', '2030/01/31', 'tomorrow', '', 20300131]) {
    assert.throws(() => tasks.createTask({ title: 'x', dueDate: bad }), ValidationError, String(bad));
  }
});
test('overdue = past due date and not done, combinable with filters', () => {
  const late = tasks.createTask({ title: 'late', assignee: 'sara', dueDate: day(-2) });
  tasks.createTask({ title: 'future', assignee: 'sara', dueDate: day(5) });
  tasks.createTask({ title: 'nodate', assignee: 'sara' });
  const lateDone = tasks.createTask({ title: 'late done', assignee: 'omar', dueDate: day(-3) });
  tasks.completeTask(lateDone.id);
  tasks.createTask({ title: 'late omar', assignee: 'omar', dueDate: day(-1) });
  assert.deepEqual(tasks.listTasks({ overdue: true }).map((t) => t.title).sort(), ['late', 'late omar']);
  assert.deepEqual(tasks.listTasks({ overdue: true, assignee: 'sara' }).map((t) => t.id), [late.id]);
});
test('a task due today is not overdue', () => {
  tasks.createTask({ title: 'today', dueDate: day(0) });
  assert.equal(tasks.listTasks({ overdue: true }).length, 0);
});
