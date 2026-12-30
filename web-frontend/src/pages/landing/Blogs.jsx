import { ArrowRight, CalendarDays, Search } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../api/client.js';

export default function Blogs() {
  const [posts, setPosts] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    api.get('/blogs')
      .then(({ data }) => active && setPosts(data))
      .catch(() => active && setError('Unable to load articles right now.'))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, []);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return posts;
    return posts.filter((post) =>
      post.title?.toLowerCase().includes(term)
      || post.excerpt?.toLowerCase().includes(term)
      || post.tags?.some((tag) => tag.toLowerCase().includes(term))
    );
  }, [posts, search]);

  return (
    <main className="min-h-[70vh] bg-slate-50">
      <section className="border-b border-slate-200 bg-slate-950 px-5 py-16 text-white lg:px-8">
        <div className="mx-auto max-w-6xl">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-400">Knowledge hub</p>
          <h1 className="mt-3 text-4xl font-black tracking-tight sm:text-5xl">Device repair insights</h1>
          <p className="mt-4 max-w-2xl text-lg leading-8 text-slate-300">
            Practical guides and technical updates for MTK, SPD, and Qualcomm workflows.
          </p>
          <div className="relative mt-8 max-w-xl">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" size={19} />
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search articles..."
              className="h-13 w-full rounded-xl border border-slate-700 bg-slate-900 pl-12 pr-4 text-white outline-none placeholder:text-slate-500 focus:border-blue-500"
            />
          </div>
        </div>
      </section>
      <section className="mx-auto max-w-6xl px-5 py-12 lg:px-8">
        {loading && <div className="grid gap-6 md:grid-cols-2">{[1, 2].map((item) => <div key={item} className="h-72 animate-pulse rounded-2xl bg-slate-200" />)}</div>}
        {error && <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-5 text-red-700">{error}</div>}
        {!loading && !error && filtered.length === 0 && (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
            <h2 className="font-bold">No articles found</h2>
            <p className="mt-2 text-sm text-slate-500">Try another title, topic, or tag.</p>
          </div>
        )}
        <div className="grid gap-6 md:grid-cols-2">
          {filtered.map((post) => (
            <Link key={post.id} to={`/blogs/${post.slug}`} className="group overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-xl">
              <div className="h-44 bg-[linear-gradient(135deg,_#172554,_#2563eb)]">
                {post.cover_url && <img src={post.cover_url} alt="" className="h-full w-full object-cover" />}
              </div>
              <div className="p-6">
                <div className="flex flex-wrap gap-2">
                  {post.tags?.slice(0, 3).map((tag) => <span key={tag} className="rounded-full bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700">{tag}</span>)}
                </div>
                <h2 className="mt-4 text-xl font-bold text-slate-950">{post.title}</h2>
                <p className="mt-3 leading-7 text-slate-600">{post.excerpt || 'Read the full technical guide.'}</p>
                <div className="mt-6 flex items-center justify-between">
                  <span className="flex items-center gap-2 text-xs text-slate-500"><CalendarDays size={14} />{new Date(post.published_at).toLocaleDateString()}</span>
                  <span className="flex items-center gap-1 text-sm font-semibold text-blue-600">Read article <ArrowRight size={15} /></span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </section>
    </main>
  );
}
