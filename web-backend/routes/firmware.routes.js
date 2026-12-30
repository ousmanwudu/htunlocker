import express from 'express';
import { pool } from '../config/db.js';
import { requireAuth } from '../middleware/auth.js';

const router = express.Router();

router.get('/', requireAuth, async (req, res) => {
  const { rows } = await req.db.query(`SELECT * FROM v_firmware_full ORDER BY id DESC LIMIT 200`);
  res.json(rows);
});

router.get('/:id', requireAuth, async (req, res) => {
  const { rows } = await req.db.query(`SELECT * FROM v_firmware_full WHERE id=$1`, [req.params.id]);
  if (!rows[0]) return res.status(404).json({ error: 'Not found' });
  res.json(rows[0]);
});

export default router;
