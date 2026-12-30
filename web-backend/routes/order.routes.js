import express from 'express';
import { pool } from '../config/db.js';
import { requireAuth, requireRole } from '../middleware/auth.js';

const router = express.Router();

// Customer: my orders
router.get('/mine', requireAuth, async (req, res) => {
  const { rows } = await req.db.query(
    `SELECT * FROM orders WHERE user_id=$1 ORDER BY created_at DESC`, [req.user.id]
  );
  res.json(rows);
});

// Admin: all orders
router.get('/', requireAuth, requireRole('admin','superadmin'), async (req, res) => {
  const { rows } = await req.db.query(
    `SELECT o.*, u.username, u.email
     FROM orders o JOIN users u ON u.id=o.user_id
     ORDER BY o.created_at DESC LIMIT 200`
  );
  res.json(rows);
});

// Create order (customer checkout)
router.post('/', requireAuth, async (req, res) => {
  const { plan, amount_cents } = req.body;
  const orderNo = 'ORD-' + Date.now();
  const { rows } = await req.db.query(
    `INSERT INTO orders (user_id, tenant_id, order_no, plan, amount_cents)
     VALUES ($1,$2,$3,$4,$5) RETURNING *`,
    [req.user.id, req.user.tenantId, orderNo, plan, amount_cents]
  );
  res.status(201).json(rows[0]);
});

// Mark paid (webhook / admin)
router.patch('/:id/paid', requireAuth, requireRole('admin','superadmin'), async (req, res) => {
  const { rows } = await req.db.query(
    `UPDATE orders SET status='paid', paid_at=NOW() WHERE id=$1 RETURNING *`,
    [req.params.id]
  );
  res.json(rows[0]);
});

export default router;
