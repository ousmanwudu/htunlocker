import express from 'express';
import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import { pool } from '../config/db.js';

const router = express.Router();

router.post('/login', async (req, res) => {
  const { username, password } = req.body;
  const { rows } = await pool.query(
    `SELECT id, username, email, password_hash, role, tenant_id, is_active
     FROM users WHERE username=$1`, [username]
  );
  const u = rows[0];
  if (!u || !u.is_active) return res.status(401).json({ error: 'Invalid credentials' });
  const ok = await bcrypt.compare(password, u.password_hash || '');
  if (!ok) return res.status(401).json({ error: 'Invalid credentials' });

  const token = jwt.sign(
    { id: u.id, username: u.username, role: u.role, tenantId: u.tenant_id },
    process.env.JWT_SECRET,
    { expiresIn: '12h' }
  );
  res.json({ token, user: { id: u.id, username: u.username, role: u.role, tenantId: u.tenant_id } });
});

router.post('/register', async (req, res) => {
  const { username, email, password } = req.body;
  const hash = await bcrypt.hash(password, 10);
  try {
    const { rows } = await pool.query(
      `INSERT INTO users (username, email, password_hash, role, tenant_id)
       VALUES ($1,$2,$3,'operator',1) RETURNING id, username, role, tenant_id`,
      [username, email, hash]
    );
    res.status(201).json(rows[0]);
  } catch (e) {
    res.status(400).json({ error: 'Username or email already exists' });
  }
});

export default router;
