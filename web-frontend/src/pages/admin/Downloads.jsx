import { Edit3, ExternalLink, Plus, Save, Trash2, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';

const emptyItem = {
  title: '',
  category: 'Tools',
  description: '',
  file_name: '',
  file_size: '',
  platform: '',
  telegram_url: '',
  published: true,
  sort_order: 0,
};

export default function AdminDownloads() {
  const [items, setItems] = useState([]);
  const [form, setForm] = useState(emptyItem);
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const load = () => api.get('/downloads/admin').then(({ data }) => setItems(data));

  useEffect(() => {
    let active = true;
    api.get('/downloads/admin')
      .then(({ data }) => active && setItems(data))
      .catch(() => active && setError('Unable to load downloads.'));
    return () => { active = false; };
  }, []);

  const edit = (item) => {
    setEditingId(item.id);
    setForm({ ...emptyItem, ...item });
    setError('');
  };
  const reset = () => { setEditingId(null); setForm(emptyItem); setError(''); };
  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const save = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    try {
      const payload = { ...form, sort_order: Number(form.sort_order) || 0 };
      if (editingId) await api.put(`/downloads/admin/${editingId}`, payload);
      else await api.post('/downloads/admin', payload);
      reset();
      await load();
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Unable to save download.');
    } finally {
      setSaving(false);
    }
  };

  const remove = async (item) => {
    if (!window.confirm(`Delete "${item.title}"?`)) return;
    try {
      await api.delete(`/downloads/admin/${item.id}`);
      setItems((current) => current.filter((row) => row.id !== item.id));
      if (editingId === item.id) reset();
    } catch {
      setError('Unable to delete download.');
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-5 py-8 lg:px-8">
      <div className="mb-7 flex items-center justify-between">
        <div><p className="text-sm font-semibold text-blue-600">Release management</p><h1 className="mt-1 text-3xl font-bold">Downloads</h1></div>
        <button type="button" onClick={reset} className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 font-semibold text-white hover:bg-blue-700"><Plus size={18} /> New download</button>
      </div>
      <div className="grid gap-6 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
          <div className="border-b border-slate-200 px-5 py-4 font-bold">Published releases</div>
          <div className="divide-y divide-slate-100">
            {items.map((item) => (
              <div key={item.id} className="flex items-start justify-between gap-4 p-5">
                <div className="min-w-0">
                  <div className="flex items-center gap-2"><h2 className="truncate font-semibold">{item.title}</h2><span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${item.published ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'}`}>{item.published ? 'Published' : 'Draft'}</span></div>
                  <p className="mt-1 text-sm text-slate-500">{item.category} · {item.platform || 'All platforms'}</p>
                  <a href={item.telegram_url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-blue-600">Telegram post <ExternalLink size={12} /></a>
                </div>
                <div className="flex gap-1"><button type="button" onClick={() => edit(item)} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100" aria-label={`Edit ${item.title}`}><Edit3 size={17} /></button><button type="button" onClick={() => remove(item)} className="rounded-lg p-2 text-slate-500 hover:bg-red-50 hover:text-red-600" aria-label={`Delete ${item.title}`}><Trash2 size={17} /></button></div>
              </div>
            ))}
            {items.length === 0 && <div className="p-8 text-center text-sm text-slate-500">No downloads yet.</div>}
          </div>
        </section>
        <form onSubmit={save} className="rounded-2xl border border-slate-200 bg-white p-6">
          <div className="mb-6 flex items-center justify-between"><h2 className="text-lg font-bold">{editingId ? 'Edit download' : 'Create download'}</h2>{editingId && <button type="button" onClick={reset} className="p-2 text-slate-500" aria-label="Cancel editing"><X size={18} /></button>}</div>
          {error && <div role="alert" className="mb-5 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}
          <div className="grid gap-4 sm:grid-cols-2">
            {[
              ['title', 'Title', 'text'], ['category', 'Category', 'text'],
              ['file_name', 'File name', 'text'], ['file_size', 'File size', 'text'],
              ['platform', 'Platform', 'text'], ['sort_order', 'Sort order', 'number'],
            ].map(([field, label, type]) => <label key={field}><span className="mb-2 block text-sm font-semibold">{label}</span><input type={type} value={form[field]} onChange={update(field)} required={['title', 'category'].includes(field)} className="h-11 w-full rounded-xl border border-slate-300 px-3 outline-none focus:border-blue-500" /></label>)}
            <label className="sm:col-span-2"><span className="mb-2 block text-sm font-semibold">Telegram post URL</span><input type="url" value={form.telegram_url} onChange={update('telegram_url')} required placeholder="https://t.me/channel/123" className="h-11 w-full rounded-xl border border-slate-300 px-3 outline-none focus:border-blue-500" /></label>
            <label className="sm:col-span-2"><span className="mb-2 block text-sm font-semibold">Description</span><textarea value={form.description} onChange={update('description')} rows={4} className="w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-blue-500" /></label>
          </div>
          <label className="mt-5 flex items-center gap-3 rounded-xl border border-slate-200 p-4"><input type="checkbox" checked={form.published} onChange={(event) => setForm({ ...form, published: event.target.checked })} className="h-4 w-4 accent-blue-600" /><span className="text-sm font-semibold">Publish on Downloads</span></label>
          <button type="submit" disabled={saving} className="mt-5 inline-flex h-11 items-center gap-2 rounded-xl bg-blue-600 px-5 font-semibold text-white hover:bg-blue-700 disabled:opacity-60"><Save size={17} /> {saving ? 'Saving...' : 'Save download'}</button>
        </form>
      </div>
    </div>
  );
}
