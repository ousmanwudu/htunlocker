import { Download, ExternalLink, Search } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { api } from '../../api/client.js';

export default function Downloads() {
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    api.get('/downloads')
      .then(({ data }) => active && setItems(data))
      .catch(() => active && setError('Unable to load downloads right now.'))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, []);

  const categories = useMemo(
    () => ['All', ...new Set(items.map((item) => item.category).filter(Boolean))],
    [items]
  );
  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    return items.filter((item) =>
      (category === 'All' || item.category === category)
      && (!term || [item.title, item.description, item.category, item.platform, item.file_name]
        .some((value) => String(value || '').toLowerCase().includes(term)))
    );
  }, [items, search, category]);

  return (
    <main className="min-h-[70vh] bg-slate-50">
      <section className="border-b border-slate-200 bg-slate-950 px-5 py-16 text-white lg:px-8">
        <div className="mx-auto max-w-6xl">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-400">Software & tools</p>
          <h1 className="mt-3 text-4xl font-black tracking-tight sm:text-5xl">Downloads</h1>
          <p className="mt-4 max-w-2xl text-lg leading-8 text-slate-300">
            Download desktop builds, service tools, and firmware packages shared through our Telegram channel.
          </p>
          <div className="relative mt-8 max-w-xl">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" size={19} />
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search tools, firmware, or platform..."
              className="h-13 w-full rounded-xl border border-slate-700 bg-slate-900 pl-12 pr-4 text-white outline-none placeholder:text-slate-500 focus:border-blue-500"
            />
          </div>
        </div>
      </section>
      <section className="mx-auto max-w-6xl px-5 py-12 lg:px-8">
        <div className="mb-8 flex flex-wrap gap-2">
          {categories.map((name) => (
            <button
              key={name}
              type="button"
              onClick={() => setCategory(name)}
              className={`rounded-full px-4 py-2 text-sm font-semibold ${category === name ? 'bg-blue-600 text-white' : 'border border-slate-300 bg-white text-slate-700 hover:bg-slate-100'}`}
            >
              {name}
            </button>
          ))}
        </div>
        {loading && <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">{[1, 2, 3].map((item) => <div key={item} className="h-64 animate-pulse rounded-2xl bg-slate-200" />)}</div>}
        {error && <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-5 text-red-700">{error}</div>}
        {!loading && !error && filtered.length === 0 && (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
            <h2 className="font-bold">No downloads found</h2>
            <p className="mt-2 text-sm text-slate-500">Try a different search or category.</p>
          </div>
        )}
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {filtered.map((item) => (
            <article key={item.id} className="flex flex-col rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-xl">
              <div className="flex items-start justify-between gap-3">
                <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">{item.category}</span>
                {item.platform && <span className="text-xs font-semibold text-slate-500">{item.platform}</span>}
              </div>
              <div className="mt-5 grid h-12 w-12 place-items-center rounded-xl bg-slate-950 text-white"><Download size={21} /></div>
              <h2 className="mt-5 text-xl font-bold">{item.title}</h2>
              {item.description && <p className="mt-3 flex-1 leading-7 text-slate-600">{item.description}</p>}
              {(item.file_name || item.file_size) && (
                <p className="mt-4 text-xs text-slate-500">{item.file_name}{item.file_name && item.file_size ? ' · ' : ''}{item.file_size}</p>
              )}
              <a href={item.telegram_url} target="_blank" rel="noreferrer" className="mt-6 inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-blue-600 font-semibold text-white hover:bg-blue-700">
                Open Telegram download <ExternalLink size={16} />
              </a>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
