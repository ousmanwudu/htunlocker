import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../../api/client.js';

export default function BlogPost() {
  const { slug } = useParams();
  const [post, setPost] = useState(null);
  useEffect(() => {
    api.get(`/blogs/${slug}`).then(r => setPost(r.data)).catch(()=>{});
  }, [slug]);

  if (!post) return <div className="p-8 text-gray-500">Loading…</div>;
  return (
    <article className="max-w-3xl mx-auto px-4 py-16">
      <h1 className="text-4xl font-bold mb-4">{post.title}</h1>
      <div className="text-sm text-gray-500 mb-8">
        {new Date(post.published_at).toLocaleDateString()} · {post.tags?.join(', ')}
      </div>
      <div className="prose max-w-none whitespace-pre-line text-gray-800">
        {post.body}
      </div>
    </article>
  );
}