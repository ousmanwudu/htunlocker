import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { api } from '../../api/client.js';

export default function Register() {
  const nav = useNavigate();
  const [f, setF] = useState({ username:'', email:'', password:'' });
  const [err, setErr] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setErr(null);
    try {
      await api.post('/auth/register', f);
      nav('/login');
    } catch (e) {
      setErr(e.response?.data?.error || 'Register failed');
    }
  };

  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4">
      <form onSubmit={submit} className="card w-full max-w-sm">
        <h1 className="text-2xl font-bold mb-6">Create account</h1>
        <label className="label">Username</label>
        <input className="input mb-4" value={f.username} onChange={e=>setF({...f,username:e.target.value})} required />
        <label className="label">Email</label>
        <input type="email" className="input mb-4" value={f.email} onChange={e=>setF({...f,email:e.target.value})} required />
        <label className="label">Password</label>
        <input type="password" className="input mb-4" value={f.password} onChange={e=>setF({...f,password:e.target.value})} required />
        {err && <div className="text-red-600 text-sm mb-3">{err}</div>}
        <button className="btn-primary w-full">Register</button>
        <div className="text-center text-sm text-gray-500 mt-4">
          Have account? <Link to="/login" className="text-brand-600">Sign in</Link>
        </div>
      </form>
    </div>
  );
}
