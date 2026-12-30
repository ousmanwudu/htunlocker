import express from 'express';
import { pool } from '../config/db.js';

const router = express.Router();

router.post('/', async (req, res) => {
  const { name, email, subject, message } = req.body;
  if (!name || !email || !message)
    return res.status(400).json({ error: 'Missing fields' });
  const { rows } = await pool.query(
    `INSERT INTO contact_messages (name, email, subject, message)
     VALUES ($1,$2,$3,$4) RETURNING id, created_at`,
    [name, email, subject, message]
  );
  res.status(201).json(rows[0]);
});

export default router;
