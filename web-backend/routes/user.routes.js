import express from 'express';
import { pool } from '../config/db.js';
import { requireAuth, requireRole } from '../middleware/auth.js';

const router = express.Router();

router.get('/', requireAuth, requireRole('admin','superadmin'), async (req, res) => {
  const { rows } = await req.db.query(
    `SELECT id, username, email, role, is_active, created_at, tenant_id
     FROM users ORDER BY created_at DESC`
  );
  res.json(rows);
});

router.patch('/:id/toggle', requireAuth, requireRole('admin','superadmin'), async (req, res) => {
  const { rows } = await req.db.query(
    `UPDATE users SET is_active = NOT is_active WHERE id=$1 RETURNING *`,
    [req.params.id]
  );
  res.json(rows[0]);
});

export default router;
