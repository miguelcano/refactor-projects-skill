const crypto = require('crypto');

const SALT_BYTES = 16;
const KEY_LENGTH = 64;

function hash(password) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const key = crypto.scryptSync(password, salt, KEY_LENGTH).toString('hex');
    return `${salt}:${key}`;
}

function verify(password, stored) {
    const [salt, key] = String(stored || '').split(':');
    if (!salt || !key) return false;
    const expected = Buffer.from(key, 'hex');
    const actual = crypto.scryptSync(password, salt, KEY_LENGTH);
    return expected.length === actual.length && crypto.timingSafeEqual(expected, actual);
}

module.exports = { hash, verify };
