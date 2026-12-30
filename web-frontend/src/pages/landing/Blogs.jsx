import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../api/client.js';

export default function Blogs() {
  const [posts, setPosts] = useState([]);
  useEffect(() => {
    api.get('/blogs').then(r => setPosts(r.data)).catch(()=>{});
  }, []);

  return (
    <div className="max-w-5xl mx-auto px-4 py-16">
      <h1 className="text-3xl font-bold mb-8">Blog</h1>
      {posts.length === 0 && <div className="text-gray-500">No posts yet.</div>}
      <div className="grid md:grid-cols-2 gap-6">
        {posts.map(p => (
          <Link key={p.id} to={`/blogs/${p.slug}`} className="card hover:shadow-md transition">
            <div className="text-xs text-brand-600 font-semibold uppercase">{p.tags?.join(' · ')}</div>
            <h3 className="text-xl font-bold mt-1">{p.title}</h3>
            <p className="text-gray-600 text-sm mt-2">{p.excerpt}</p>
            <div className="text-xs text-gray-400 mt-4">
              {new Date(p.published_at).toLocaleDateString()}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}