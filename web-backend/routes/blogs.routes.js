import express from 'express';
import { pool } from '../config/db.js';

const router = express.Router();

router.get('/', async (req, res) => {
  const { rows } = await pool.query(
    `SELECT id, slug, title, excerpt, cover_url, tags, published_at
     FROM blog_posts WHERE published=TRUE ORDER BY published_at DESC`
  );
  res.json(rows);
});

router.get('/:slug', async (req, res) => {
  const { rows } = await pool.query(
    `SELECT * FROM blog_posts WHERE slug=$1 AND published=TRUE`, [req.params.slug]
  );
  if (!rows[0]) return res.status(404).json({ error: 'Not found' });
  res.json(rows[0]);
});

export default router;
