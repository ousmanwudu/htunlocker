import express from 'express';
import { pool } from '../config/db.js';

const router = express.Router();

router.get('/', async (req, res) => {
  try {
    const search = String(req.query.search || '').trim();
    const limit = Math.min(Math.max(Number(req.query.limit) || 20, 1), 100);
    const offset = Math.max(Number(req.query.offset) || 0, 0);
    const params = [limit, offset];
    let where = 'published=TRUE';
    if (search) {
      params.push(`%${search}%`);
      where += ` AND (title ILIKE $${params.length} OR excerpt ILIKE $${params.length} OR $${params.length} = ANY(tags))`;
    }
    const { rows } = await pool.query(
      `SELECT id, slug, title, excerpt, cover_url, tags, published_at
       FROM blog_posts
       WHERE ${where}
       ORDER BY published_at DESC
       LIMIT $1 OFFSET $2`,
      params
    );
    res.json(rows);
  } catch (error) {
    console.error('Failed to list blog posts:', error);
    res.status(500).json({ error: 'Unable to load blog posts' });
  }
});

router.get('/:slug', async (req, res) => {
  try {
    const { rows } = await pool.query(
      `SELECT * FROM blog_posts WHERE slug=$1 AND published=TRUE`,
      [req.params.slug]
    );
    if (!rows[0]) return res.status(404).json({ error: 'Blog post not found' });
    res.json(rows[0]);
  } catch (error) {
    console.error('Failed to load blog post:', error);
    res.status(500).json({ error: 'Unable to load blog post' });
  }
});

export default router;
