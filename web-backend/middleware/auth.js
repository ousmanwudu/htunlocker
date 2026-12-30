import jwt from 'jsonwebtoken';
import { pool } from '../config/db.js';

export async function requireAuth(req, res, next) {
  const h = req.headers.authorization || '';
  const token = h.startsWith('Bearer ') ? h.slice(7) : null;
  if (!token) return res.status(401).json({ error: 'No token' });
  try {
    req.user = jwt.verify(token, process.env.JWT_SECRET);
    const tenantId = Number(req.user.tenantId);
    if (!Number.isInteger(tenantId) || tenantId <= 0) {
      return res.status(403).json({ error: 'User has no valid tenant' });
    }
    const client = await pool.connect();
    try {
      await client.query('BEGIN');
      await client.query(
        "SELECT set_config('app.tenant_id', $1, true)", [String(tenantId)]
      );
    } catch (error) {
      client.release();
      throw error;
    }
    req.db = client;
    let finished = false;
    const finish = async () => {
      if (finished) return;
      finished = true;
      try {
        if (res.statusCode < 400) await client.query('COMMIT');
        else await client.query('ROLLBACK');
      } catch {
        await client.query('ROLLBACK').catch(() => {});
      } finally {
        client.release();
      }
    };
    res.once('finish', finish);
    res.once('close', finish);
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
  const tenantId = Number(req.headers['x-tenant-id']);
  if (!Number.isInteger(tenantId) || tenantId <= 0)
    return res.status(400).json({ error: 'X-Tenant-ID is required' });
  const client = await pool.connect();
  try {
    await client.query('BEGIN');
    await client.query(
      "SELECT set_config('app.tenant_id', $1, true)", [String(tenantId)]
    );
    const { rows } = await client.query(
      `SELECT * FROM api_keys WHERE key_prefix=$1 AND key_hash=$2
       AND tenant_id=$3 AND is_active=TRUE`, [prefix, hash, tenantId]
    );
    if (!rows[0]) {
      await client.query('ROLLBACK');
      client.release();
      return res.status(401).json({ error: 'Invalid API key' });
    }
    req.apiKey = rows[0];
    req.tenantId = rows[0].tenant_id;
    req.db = client;
    let finished = false;
    const finish = async () => {
      if (finished) return;
      finished = true;
      try {
        if (res.statusCode < 400) await client.query('COMMIT');
        else await client.query('ROLLBACK');
      } finally {
        client.release();
      }
    };
    res.once('finish', finish);
    res.once('close', finish);
    next();
  } catch (error) {
    await client.query('ROLLBACK').catch(() => {});
    client.release();
    next(error);
  }
}
