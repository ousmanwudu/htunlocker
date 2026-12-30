import express from 'express';
import { pool } from '../config/db.js';
import { requireAuth, requireRole } from '../middleware/auth.js';

const router = express.Router();
const adminOnly = [requireAuth, requireRole('admin', 'superadmin')];

const validateUrl = (url) => {
  try {
    const parsed = new URL(url);
    return parsed.protocol === 'https:' && parsed.hostname.endsWith('t.me');
  } catch {
    return false;
  }
};

router.get('/', async (req, res) => {
  try {
    const { rows } = await pool.query(
      `SELECT id, title, category, description, file_name, file_size,
              platform, telegram_url, sort_order, created_at, updated_at
       FROM download_items
       WHERE published=TRUE
       ORDER BY sort_order ASC, created_at DESC`
    );
    res.json(rows);
  } catch (error) {
    console.error('Failed to list downloads:', error);
    res.status(500).json({ error: 'Unable to load downloads' });
  }
});

router.get('/admin', ...adminOnly, async (req, res) => {
  try {
    const { rows } = await req.db.query(
      `SELECT * FROM download_items ORDER BY sort_order ASC, created_at DESC`
    );
    res.json(rows);
  } catch (error) {
    console.error('Failed to list admin downloads:', error);
    res.status(500).json({ error: 'Unable to load downloads' });
  }
});

router.post('/admin', ...adminOnly, async (req, res) => {
  try {
    const telegramUrl = String(req.body.telegram_url || '').trim();
    const title = String(req.body.title || '').trim();
    const category = String(req.body.category || '').trim();
    if (!title || !category || !validateUrl(telegramUrl)) {
      return res.status(400).json({ error: 'Title, category, and a valid Telegram post URL are required' });
    }
    const { rows } = await req.db.query(
      `INSERT INTO download_items
         (title, category, description, file_name, file_size, platform,
          telegram_url, published, sort_order)
       VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
       RETURNING *`,
      [
        title,
        category,
        String(req.body.description || '').trim(),
        String(req.body.file_name || '').trim(),
        String(req.body.file_size || '').trim(),
        String(req.body.platform || '').trim(),
        telegramUrl,
        Boolean(req.body.published),
        Math.max(Number(req.body.sort_order) || 0, 0),
      ]
    );
    res.status(201).json(rows[0]);
  } catch (error) {
    console.error('Failed to create download:', error);
    res.status(500).json({ error: 'Unable to create download' });
  }
});

router.put('/admin/:id', ...adminOnly, async (req, res) => {
  try {
    const id = Number(req.params.id);
    const telegramUrl = String(req.body.telegram_url || '').trim();
    const title = String(req.body.title || '').trim();
    const category = String(req.body.category || '').trim();
    if (!Number.isInteger(id) || id <= 0 || !title || !category || !validateUrl(telegramUrl)) {
      return res.status(400).json({ error: 'Valid download data is required' });
    }
    const { rows } = await req.db.query(
      `UPDATE download_items SET
         title=$1, category=$2, description=$3, file_name=$4, file_size=$5,
         platform=$6, telegram_url=$7, published=$8, sort_order=$9, updated_at=NOW()
       WHERE id=$10 RETURNING *`,
      [
        title,
        category,
        String(req.body.description || '').trim(),
        String(req.body.file_name || '').trim(),
        String(req.body.file_size || '').trim(),
        String(req.body.platform || '').trim(),
        telegramUrl,
        Boolean(req.body.published),
        Math.max(Number(req.body.sort_order) || 0, 0),
        id,
      ]
    );
    if (!rows[0]) return res.status(404).json({ error: 'Download not found' });
    res.json(rows[0]);
  } catch (error) {
    console.error('Failed to update download:', error);
    res.status(500).json({ error: 'Unable to update download' });
  }
});

router.delete('/admin/:id', ...adminOnly, async (req, res) => {
  try {
    const id = Number(req.params.id);
    const { rows } = await req.db.query(
      'DELETE FROM download_items WHERE id=$1 RETURNING id',
      [id]
    );
    if (!rows[0]) return res.status(404).json({ error: 'Download not found' });
    res.status(204).send();
  } catch (error) {
    console.error('Failed to delete download:', error);
    res.status(500).json({ error: 'Unable to delete download' });
  }
});

export default router;
