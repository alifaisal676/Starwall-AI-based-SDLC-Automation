const { ValidationError } = require('./errors');

function requireText(value, field, max = 200) {
  if (typeof value !== 'string' || value.trim() === '') {
    throw new ValidationError(`${field} is required`);
  }
  if (value.trim().length > max) {
    throw new ValidationError(`${field} must be at most ${max} characters`);
  }
  return value.trim();
}

module.exports = { requireText };
