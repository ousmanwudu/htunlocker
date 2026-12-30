import express from 'express';
import { pool } from '../config/db.js';
import { requireAuth, requireRole } from '../middleware/auth.js';

const router = express.Router();

router.get('/mine', requireAuth, async (req, res) => {
  const { rows } = await req.db.query(
    `SELECT * FROM licenses WHERE user_id=$1 ORDER BY created_at DESC`, [req.user.id]
  );
  res.json(rows);
});

router.get('/', requireAuth, requireRole('admin','superadmin'), async (req, res) => {
  const { rows } = await req.db.query(
    `SELECT l.*, u.username, u.email
     FROM licenses l JOIN users u ON u.id=l.user_id
     ORDER BY l.created_at DESC LIMIT 200`
  );
  res.json(rows);
});

export default router;
