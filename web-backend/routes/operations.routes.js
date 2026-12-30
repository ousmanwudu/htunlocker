
import express from 'express';
import { pool } from '../config/db.js';
import { requireAuth, requireRole } from '../middleware/auth.js';

const router = express.Router();

router.get('/mine', requireAuth, async (req, res) => {
  const { rows } = await req.db.query(
    `SELECT * FROM v_operations_recent WHERE triggered_by=$1 ORDER BY created_at DESC LIMIT 100`,
    [req.user.id]
  );
  res.json(rows);
});

router.get('/', requireAuth, requireRole('admin', 'superadmin'), async (req, res) => {
  const { rows } = await req.db.query(
    `SELECT * FROM v_operations_recent LIMIT 200`
  );
  res.json(rows);
});

export default router;
