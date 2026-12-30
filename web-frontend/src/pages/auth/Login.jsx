import { Eye, EyeOff, LockKeyhole, UserRound, Zap } from 'lucide-react';
import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/auth.js';
import { appConfig } from '../../config/app.js';

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ username: '', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(form.username.trim(), form.password);
      nav(user.role === 'admin' || user.role === 'superadmin' ? '/admin' : '/app');
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Unable to sign in. Check your connection and try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-[calc(100vh-64px)] overflow-hidden bg-slate-50">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,_rgba(37,99,235,0.14),_transparent_35%),radial-gradient(circle_at_bottom_right,_rgba(14,165,233,0.12),_transparent_32%)]" />
      <div className="relative mx-auto grid min-h-[calc(100vh-64px)] max-w-6xl items-center gap-12 px-5 py-12 lg:grid-cols-2 lg:px-8">
        <div className="hidden lg:block">
          <div className="mb-6 grid h-12 w-12 place-items-center rounded-2xl bg-blue-600 text-white shadow-lg shadow-blue-600/20">
            <Zap size={22} fill="currentColor" />
          </div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-600">Secure workspace</p>
          <h1 className="mt-4 max-w-lg text-5xl font-black tracking-tight text-slate-950">
            Your device workflows, in one place.
          </h1>
          <p className="mt-5 max-w-lg text-lg leading-8 text-slate-600">
            Sign in to manage operations, monitor progress, and keep every repair traceable.
          </p>
        </div>

        <div className="mx-auto w-full max-w-md rounded-3xl border border-slate-200 bg-white p-7 shadow-xl shadow-slate-900/5 sm:p-9">
          <div className="mb-8">
            <p className="text-sm font-semibold text-blue-600">Welcome back</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">Sign in to your account</h2>
            <p className="mt-2 text-sm text-slate-500">Enter your credentials to continue.</p>
          </div>
          {location.state?.registered && (
            <div role="status" className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
              Account created successfully. Sign in to continue.
            </div>
          )}
          <form onSubmit={submit} noValidate>
            <label htmlFor="login-username" className="mb-2 block text-sm font-semibold text-slate-700">Username</label>
            <div className="relative mb-5">
              <UserRound className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
              <input
                id="login-username"
                autoComplete="username"
                value={form.username}
                onChange={(event) => setForm({ ...form, username: event.target.value })}
                className="h-12 w-full rounded-xl border border-slate-300 pl-11 pr-4 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10"
                placeholder="Enter your username"
                required
              />
            </div>
            <label htmlFor="login-password" className="mb-2 block text-sm font-semibold text-slate-700">Password</label>
            <div className="relative mb-5">
              <LockKeyhole className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
              <input
                id="login-password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                value={form.password}
                onChange={(event) => setForm({ ...form, password: event.target.value })}
                className="h-12 w-full rounded-xl border border-slate-300 pl-11 pr-12 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10"
                placeholder="Enter your password"
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword((value) => !value)}
                className="absolute right-3 top-1/2 -translate-y-1/2 rounded-md p-1 text-slate-400 hover:text-slate-700"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            {error && <div role="alert" className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
            <button
              type="submit"
              disabled={loading}
              className="h-12 w-full rounded-xl bg-blue-600 font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? 'Signing in...' : 'Sign in'}
            </button>
          </form>
          <p className="mt-7 text-center text-sm text-slate-500">
            New to {appConfig.name}? <Link to="/register" className="font-semibold text-blue-600 hover:text-blue-700">Create an account</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
