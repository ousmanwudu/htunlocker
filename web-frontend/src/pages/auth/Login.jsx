import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext.jsx';

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const [u, setU] = useState('');
  const [p, setP] = useState('');
  const [err, setErr] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setErr(null);
    try {
      const user = await login(u, p);
      nav(user.role === 'admin' || user.role === 'superadmin' ? '/admin' : '/app');
    } catch (e) {
      setErr(e.response?.data?.error || 'Login failed');
    }
  };

  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4">
      <form onSubmit={submit} className="card w-full max-w-sm">
        <h1 className="text-2xl font-bold mb-6">Sign in</h1>
        <label className="label">Username</label>
        <input className="input mb-4" value={u} onChange={e=>setU(e.target.value)} required />
        <label className="label">Password</label>
        <input type="password" className="input mb-4" value={p} onChange={e=>setP(e.target.value)} required />
        {err && <div className="text-red-600 text-sm mb-3">{err}</div>}
        <button className="btn-primary w-full">Sign in</button>
        <div className="text-center text-sm text-gray-500 mt-4">
          No account? <Link to="/register" className="text-brand-600">Register</Link>
        </div>
      </form>
    </div>
  );
}
