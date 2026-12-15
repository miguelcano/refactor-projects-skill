const crypto = require('crypto');

const SALT_BYTES = 16;
const KEY_LENGTH = 64;

function hash(password) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    return `${salt}:${crypto.scryptSync(password, salt, KEY_LENGTH).toString('hex')}`;
}

function verify(password, stored) {
    if (!stored) return false;
    const [salt, key] = stored.split(':');
    const expected = Buffer.from(key, 'hex');
    const actual = crypto.scryptSync(password, salt, KEY_LENGTH);
    return expected.length === actual.length && crypto.timingSafeEqual(expected, actual);
}

module.exports = { hash, verify };
