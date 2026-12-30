import { ArrowLeft, CalendarDays, Tag } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../../api/client.js';

export default function BlogPost() {
  const { slug } = useParams();
  const [post, setPost] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    api.get(`/blogs/${encodeURIComponent(slug)}`)
      .then(({ data }) => active && setPost(data))
      .catch((requestError) => active && setError(requestError.response?.status === 404 ? 'This article could not be found.' : 'Unable to load this article.'))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, [slug]);

  if (loading) return <div className="mx-auto max-w-3xl px-5 py-16"><div className="h-10 w-3/4 animate-pulse rounded bg-slate-200" /><div className="mt-6 h-96 animate-pulse rounded-2xl bg-slate-100" /></div>;
  if (error) return <div className="mx-auto max-w-3xl px-5 py-16"><Link to="/blogs" className="inline-flex items-center gap-2 text-sm font-semibold text-blue-600"><ArrowLeft size={16} /> Back to articles</Link><div role="alert" className="mt-6 rounded-xl border border-red-200 bg-red-50 p-5 text-red-700">{error}</div></div>;

  return (
    <article className="bg-white">
      <div className="border-b border-slate-200 bg-slate-950 px-5 py-16 text-white lg:px-8">
        <div className="mx-auto max-w-3xl">
          <Link to="/blogs" className="inline-flex items-center gap-2 text-sm font-semibold text-slate-300 hover:text-white"><ArrowLeft size={16} /> All articles</Link>
          <h1 className="mt-7 text-4xl font-black leading-tight tracking-tight sm:text-5xl">{post.title}</h1>
          <div className="mt-6 flex flex-wrap items-center gap-5 text-sm text-slate-300">
            <span className="flex items-center gap-2"><CalendarDays size={15} />{new Date(post.published_at).toLocaleDateString()}</span>
            {post.tags?.length > 0 && <span className="flex items-center gap-2"><Tag size={15} />{post.tags.join(', ')}</span>}
          </div>
        </div>
      </div>
      <div className="mx-auto max-w-3xl px-5 py-14 lg:px-8">
        {post.excerpt && <p className="mb-10 border-l-4 border-blue-600 pl-5 text-xl leading-8 text-slate-600">{post.excerpt}</p>}
        <div className="whitespace-pre-line text-base leading-8 text-slate-700">{post.body}</div>
      </div>
    </article>
  );
}
