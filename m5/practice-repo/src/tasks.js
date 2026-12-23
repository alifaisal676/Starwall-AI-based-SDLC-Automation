const { requireText } = require('./validation');
const { NotFoundError } = require('./errors');

// In-memory store. Use reset() in tests.
let tasks = [];
let nextId = 1;

function reset() {
  tasks = [];
  nextId = 1;
}

function createTask({ title, assignee } = {}) {
  const task = {
    id: nextId++,
    title: requireText(title, 'title'),
    assignee: assignee ? requireText(assignee, 'assignee', 100) : null,
    status: 'open',
    createdAt: new Date().toISOString(),
  };
  tasks.push(task);
  return { ...task };
}

function getTask(id) {
  const task = tasks.find((t) => t.id === id);
  if (!task) throw new NotFoundError(`task ${id} not found`);
  return { ...task };
}

function listTasks({ status, assignee } = {}) {
  return tasks
    .filter((t) => (status ? t.status === status : true))
    .filter((t) => (assignee ? t.assignee === assignee : true))
    .map((t) => ({ ...t }));
}

function completeTask(id) {
  const task = tasks.find((t) => t.id === id);
  if (!task) return undefined;
  task.status = 'done';
  return { ...task };
}

module.exports = { reset, createTask, getTask, listTasks, completeTask };
