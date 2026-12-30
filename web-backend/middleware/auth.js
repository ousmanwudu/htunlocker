import jwt from 'jsonwebtoken';

export function requireAuth(req, res, next) {
  const h = req.headers.authorization || '';
  const token = h.startsWith('Bearer ') ? h.slice(7) : null;
  if (!token) return res.status(401).json({ error: 'No token' });
  try {
    req.user = jwt.verify(token, process.env.JWT_SECRET);
    next();
  } catch {
    return res.status(401).json({ error: 'Invalid token' });
  }
}

export function requireRole(...roles) {
  return (req, res, next) => {
    if (!req.user || !roles.includes(req.user.role))
      return res.status(403).json({ error: 'Forbidden' });
    next();
  };
}

// Desktop/worker auth: API key
export async function requireApiKey(req, res, next) {
  const key = req.headers['x-api-key'];
  if (!key) return res.status(401).json({ error: 'Missing API key' });
  const crypto = await import('crypto');
  const hash = crypto.createHash('sha256').update(key).digest('hex');
  const prefix = key.slice(0, 12);
  const { pool } = await import('../config/db.js');
  const { rows } = await pool.query(
    `SELECT * FROM api_keys WHERE key_prefix=$1 AND key_hash=$2 AND is_active=TRUE`,
    [prefix, hash]
  );
  if (!rows[0]) return res.status(401).json({ error: 'Invalid API key' });
  req.apiKey = rows[0];
  req.tenantId = rows[0].tenant_id;
  next();
}
