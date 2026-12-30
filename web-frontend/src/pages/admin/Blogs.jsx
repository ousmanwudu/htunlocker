import { Edit3, Plus, Save, Trash2, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';

const emptyPost = {
  title: '',
  slug: '',
  excerpt: '',
  body: '',
  cover_url: '',
  tags: '',
  published: false,
};

export default function AdminBlogs() {
  const [posts, setPosts] = useState([]);
  const [form, setForm] = useState(emptyPost);
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const load = async () => {
    try {
      const { data } = await api.get('/blogs/admin');
      setPosts(data);
    } catch {
      setError('Unable to load blog posts.');
    }
  };

  useEffect(() => {
    let active = true;
    api.get('/blogs/admin')
      .then(({ data }) => active && setPosts(data))
      .catch(() => active && setError('Unable to load blog posts.'));
    return () => { active = false; };
  }, []);

  const edit = (post) => {
    setEditingId(post.id);
    setForm({
      title: post.title || '',
      slug: post.slug || '',
      excerpt: post.excerpt || '',
      body: post.body || '',
      cover_url: post.cover_url || '',
      tags: post.tags?.join(', ') || '',
      published: Boolean(post.published),
    });
    setError('');
  };

  const reset = () => {
    setEditingId(null);
    setForm(emptyPost);
    setError('');
  };

  const save = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    try {
      const payload = {
        ...form,
        tags: form.tags.split(',').map((tag) => tag.trim()).filter(Boolean),
      };
      if (editingId) {
        await api.put(`/blogs/admin/${editingId}`, payload);
      } else {
        await api.post('/blogs/admin', payload);
      }
      reset();
      await load();
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Unable to save blog post.');
    } finally {
      setSaving(false);
    }
  };

  const remove = async (post) => {
    if (!window.confirm(`Delete "${post.title}"?`)) return;
    try {
      await api.delete(`/blogs/admin/${post.id}`);
      setPosts((current) => current.filter((item) => item.id !== post.id));
      if (editingId === post.id) reset();
    } catch {
      setError('Unable to delete blog post.');
    }
  };

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  return (
    <div className="mx-auto max-w-7xl px-5 py-8 lg:px-8">
      <div className="mb-7 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-blue-600">Content management</p>
          <h1 className="mt-1 text-3xl font-bold tracking-tight">Blog posts</h1>
        </div>
        <button type="button" onClick={reset} className="inline-flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 font-semibold text-white hover:bg-blue-700">
          <Plus size={18} /> New post
        </button>
      </div>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
          <div className="border-b border-slate-200 px-5 py-4">
            <h2 className="font-bold">Published and draft posts</h2>
          </div>
          <div className="divide-y divide-slate-100">
            {posts.map((post) => (
              <div key={post.id} className="flex items-start justify-between gap-4 p-5">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h3 className="truncate font-semibold">{post.title}</h3>
                    <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${post.published ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'}`}>
                      {post.published ? 'Published' : 'Draft'}
                    </span>
                  </div>
                  <p className="mt-1 truncate text-sm text-slate-500">/{post.slug}</p>
                </div>
                <div className="flex gap-1">
                  <button type="button" onClick={() => edit(post)} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-blue-600" aria-label={`Edit ${post.title}`}><Edit3 size={17} /></button>
                  <button type="button" onClick={() => remove(post)} className="rounded-lg p-2 text-slate-500 hover:bg-red-50 hover:text-red-600" aria-label={`Delete ${post.title}`}><Trash2 size={17} /></button>
                </div>
              </div>
            ))}
            {posts.length === 0 && <div className="p-8 text-center text-sm text-slate-500">No posts yet.</div>}
          </div>
        </section>

        <form onSubmit={save} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
          <div className="mb-6 flex items-center justify-between">
            <h2 className="text-lg font-bold">{editingId ? 'Edit post' : 'Create post'}</h2>
            {editingId && <button type="button" onClick={reset} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100" aria-label="Cancel editing"><X size={18} /></button>}
          </div>
          {error && <div role="alert" className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
          <div className="grid gap-5 sm:grid-cols-2">
            <label className="sm:col-span-2">
              <span className="mb-2 block text-sm font-semibold">Title</span>
              <input value={form.title} onChange={update('title')} required className="h-11 w-full rounded-xl border border-slate-300 px-3 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10" />
            </label>
            <label className="sm:col-span-2">
              <span className="mb-2 block text-sm font-semibold">Slug</span>
              <input value={form.slug} onChange={update('slug')} placeholder="Generated from title when empty" className="h-11 w-full rounded-xl border border-slate-300 px-3 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10" />
            </label>
            <label className="sm:col-span-2">
              <span className="mb-2 block text-sm font-semibold">Excerpt</span>
              <textarea value={form.excerpt} onChange={update('excerpt')} rows={2} className="w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10" />
            </label>
            <label className="sm:col-span-2">
              <span className="mb-2 block text-sm font-semibold">Body</span>
              <textarea value={form.body} onChange={update('body')} required rows={10} className="w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10" />
            </label>
            <label>
              <span className="mb-2 block text-sm font-semibold">Cover URL</span>
              <input type="url" value={form.cover_url} onChange={update('cover_url')} className="h-11 w-full rounded-xl border border-slate-300 px-3 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10" />
            </label>
            <label>
              <span className="mb-2 block text-sm font-semibold">Tags</span>
              <input value={form.tags} onChange={update('tags')} placeholder="MTK, Guide" className="h-11 w-full rounded-xl border border-slate-300 px-3 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10" />
            </label>
          </div>
          <label className="mt-5 flex items-center gap-3 rounded-xl border border-slate-200 p-4">
            <input type="checkbox" checked={form.published} onChange={(event) => setForm({ ...form, published: event.target.checked })} className="h-4 w-4 accent-blue-600" />
            <span className="text-sm font-semibold">Publish immediately</span>
          </label>
          <button type="submit" disabled={saving} className="mt-5 inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 font-semibold text-white hover:bg-blue-700 disabled:opacity-60">
            <Save size={17} /> {saving ? 'Saving...' : 'Save post'}
          </button>
        </form>
      </div>
    </div>
  );
}
