import express from 'express';
import { pool } from '../config/db.js';
import { requireAuth, requireRole } from '../middleware/auth.js';

const router = express.Router();

const adminOnly = [requireAuth, requireRole('admin', 'superadmin')];

const normalizeTags = (tags) => {
  if (Array.isArray(tags)) return tags.map((tag) => String(tag).trim()).filter(Boolean);
  return String(tags || '')
    .split(',')
    .map((tag) => tag.trim())
    .filter(Boolean);
};

const normalizeSlug = (value) =>
  String(value || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');

router.get('/admin', ...adminOnly, async (req, res) => {
  try {
    const { rows } = await req.db.query(
      `SELECT id, slug, title, excerpt, body, cover_url, tags, published,
              published_at, created_at, updated_at
       FROM blog_posts ORDER BY updated_at DESC`
    );
    res.json(rows);
  } catch (error) {
    console.error('Failed to list admin blog posts:', error);
    res.status(500).json({ error: 'Unable to load blog posts' });
  }
});

router.post('/admin', ...adminOnly, async (req, res) => {
  try {
    const title = String(req.body.title || '').trim();
    const slug = normalizeSlug(req.body.slug || title);
    const body = String(req.body.body || '').trim();
    if (!title || !slug || !body) {
      return res.status(400).json({ error: 'Title, slug, and body are required' });
    }
    const published = Boolean(req.body.published);
    const publishedAt = published ? (req.body.published_at || new Date().toISOString()) : null;
    const { rows } = await req.db.query(
      `INSERT INTO blog_posts
         (slug, title, excerpt, body, cover_url, author_id, tags, published, published_at)
       VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
       RETURNING *`,
      [
        slug,
        title,
        String(req.body.excerpt || '').trim(),
        body,
        String(req.body.cover_url || '').trim() || null,
        req.user.id,
        normalizeTags(req.body.tags),
        published,
        publishedAt,
      ]
    );
    res.status(201).json(rows[0]);
  } catch (error) {
    if (error.code === '23505') {
      return res.status(409).json({ error: 'A blog post with that slug already exists' });
    }
    console.error('Failed to create blog post:', error);
    res.status(500).json({ error: 'Unable to create blog post' });
  }
});

router.put('/admin/:id', ...adminOnly, async (req, res) => {
  try {
    const id = Number(req.params.id);
    const title = String(req.body.title || '').trim();
    const slug = normalizeSlug(req.body.slug || title);
    const body = String(req.body.body || '').trim();
    if (!Number.isInteger(id) || id <= 0 || !title || !slug || !body) {
      return res.status(400).json({ error: 'Valid post data is required' });
    }
    const published = Boolean(req.body.published);
    const { rows } = await req.db.query(
      `UPDATE blog_posts
       SET slug=$1, title=$2, excerpt=$3, body=$4, cover_url=$5,
           tags=$6, published=$7,
           published_at=CASE
             WHEN $7 THEN COALESCE(published_at, $8)
             ELSE NULL
           END,
           updated_at=NOW()
       WHERE id=$9
       RETURNING *`,
      [
        slug,
        title,
        String(req.body.excerpt || '').trim(),
        body,
        String(req.body.cover_url || '').trim() || null,
        normalizeTags(req.body.tags),
        published,
        req.body.published_at || new Date().toISOString(),
        id,
      ]
    );
    if (!rows[0]) return res.status(404).json({ error: 'Blog post not found' });
    res.json(rows[0]);
  } catch (error) {
    if (error.code === '23505') {
      return res.status(409).json({ error: 'A blog post with that slug already exists' });
    }
    console.error('Failed to update blog post:', error);
    res.status(500).json({ error: 'Unable to update blog post' });
  }
});

router.delete('/admin/:id', ...adminOnly, async (req, res) => {
  try {
    const id = Number(req.params.id);
    const { rows } = await req.db.query(
      'DELETE FROM blog_posts WHERE id=$1 RETURNING id',
      [id]
    );
    if (!rows[0]) return res.status(404).json({ error: 'Blog post not found' });
    res.status(204).send();
  } catch (error) {
    console.error('Failed to delete blog post:', error);
    res.status(500).json({ error: 'Unable to delete blog post' });
  }
});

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
