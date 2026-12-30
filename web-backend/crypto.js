import crypto from 'node:crypto'

// Option 1: Random hex string (for IDs, tokens)
const id = crypto.randomBytes(20).toString('hex');
console.log(id); // e.g. 'f26d60305dae929ef8640a75e70dd78ab809cfe9'

// Option 2: SHA-256 hash of random bytes
const hash = crypto
  .createHash('sha256')
  .update(crypto.randomBytes(16))
  .digest('hex');
console.log(hash); // 64-character hex string   