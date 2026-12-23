const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const tasks = require(path.resolve('src/tasks'));
const { ValidationError } = require(path.resolve('src/errors'));

test.beforeEach(() => tasks.reset());
const make = (n, extra = {}) => { for (let i = 1; i <= n; i++) tasks.createTask({ title: `t${i}`, ...extra }); };

test('pages, totals and defaults', () => {
  make(45);
  const p1 = tasks.listTasksPage();
  assert.equal(p1.items.length, 20);
  assert.deepEqual([p1.total, p1.page, p1.pageSize, p1.totalPages], [45, 1, 20, 3]);
  const p3 = tasks.listTasksPage({ page: 3, pageSize: 20 });
  assert.deepEqual(p3.items.map((t) => t.title), ['t41', 't42', 't43', 't44', 't45']);
  assert.deepEqual(tasks.listTasksPage({ page: 4 }).items, []);
});
test('filters apply before paging; empty result has totalPages 1', () => {
  make(3, { assignee: 'sara' });
  make(2, { assignee: 'omar' });
  const r = tasks.listTasksPage({ assignee: 'omar', pageSize: 1 });
  assert.deepEqual([r.total, r.totalPages, r.items.length], [2, 2, 1]);
  const none = tasks.listTasksPage({ assignee: 'nobody' });
  assert.deepEqual([none.total, none.totalPages, none.items.length], [0, 1, 0]);
});
test('invalid page and pageSize are rejected', () => {
  for (const bad of [{ page: 0 }, { page: 1.5 }, { page: '2' }, { pageSize: 0 }, { pageSize: 101 }, { pageSize: 2.5 }]) {
    assert.throws(() => tasks.listTasksPage(bad), ValidationError, JSON.stringify(bad));
  }
});
test('listTasks is unchanged', () => {
  make(25);
  assert.equal(tasks.listTasks().length, 25);
});
