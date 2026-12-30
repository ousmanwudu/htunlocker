import express from 'express';
import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import { pool } from '../config/db.js';

const router = express.Router();

router.post('/login', async (req, res) => {
  try {
    const username = String(req.body.username || '').trim();
    const password = String(req.body.password || '');
    if (!username || !password) {
      return res.status(400).json({ error: 'Username and password are required' });
    }

    const { rows } = await pool.query(
      `SELECT id, username, email, password_hash, role, tenant_id, is_active
       FROM users WHERE LOWER(username)=LOWER($1)`, [username]
    );
    const u = rows[0];
    if (!u || !u.is_active) {
      return res.status(401).json({ error: 'Invalid username or password' });
    }
    const ok = await bcrypt.compare(password, u.password_hash || '');
    if (!ok) {
      return res.status(401).json({ error: 'Invalid username or password' });
    }

    const tenantId = u.tenant_id || Number(process.env.DEFAULT_TENANT_ID || 1);
    const token = jwt.sign(
      { id: u.id, username: u.username, role: u.role, tenantId },
      process.env.JWT_SECRET,
      { expiresIn: '12h' }
    );
    res.json({
      token,
      user: { id: u.id, username: u.username, role: u.role, tenantId },
    });
  } catch (error) {
    console.error('Login failed:', error);
    res.status(500).json({ error: 'Unable to sign in right now' });
  }
});

router.post('/register', async (req, res) => {
  try {
    const username = String(req.body.username || '').trim();
    const email = String(req.body.email || '').trim().toLowerCase();
    const password = String(req.body.password || '');
    if (!username || !email || password.length < 8) {
      return res.status(400).json({ error: 'Use a username, valid email, and password of at least 8 characters' });
    }

    const tenantId = Number(process.env.DEFAULT_TENANT_ID || 1);
    const hash = await bcrypt.hash(password, 12);
    const { rows } = await pool.query(
      `INSERT INTO users (username, email, password_hash, role, tenant_id)
       VALUES ($1,$2,$3,'operator',$4)
       RETURNING id, username, email, role, tenant_id`,
      [username, email, hash, tenantId]
    );
    res.status(201).json({
      user: {
        id: rows[0].id,
        username: rows[0].username,
        email: rows[0].email,
        role: rows[0].role,
        tenantId: rows[0].tenant_id,
      },
    });
  } catch (error) {
    if (error.code === '23505') {
      return res.status(409).json({ error: 'That username or email is already registered' });
    }
    console.error('Registration failed:', error);
    res.status(500).json({ error: 'Unable to create your account right now' });
  }
});

export default router;
