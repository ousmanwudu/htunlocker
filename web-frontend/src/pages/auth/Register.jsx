import { Eye, EyeOff, LockKeyhole, Mail, ShieldCheck, UserRound, Zap } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../../api/client.js';

const initialForm = { username: '', email: '', password: '', confirmPassword: '' };

export default function Register() {
  const nav = useNavigate();
  const [form, setForm] = useState(initialForm);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const submit = async (event) => {
    event.preventDefault();
    setError('');
    if (form.password !== form.confirmPassword) {
      setError('Passwords do not match');
      return;
    }
    setLoading(true);
    try {
      await api.post('/auth/register', {
        username: form.username.trim(),
        email: form.email.trim(),
        password: form.password,
      });
      nav('/login', { state: { registered: true } });
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Unable to create your account. Check your connection and try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-[calc(100vh-64px)] overflow-hidden bg-slate-50">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_right,_rgba(37,99,235,0.14),_transparent_35%),radial-gradient(circle_at_bottom_left,_rgba(14,165,233,0.12),_transparent_32%)]" />
      <div className="relative mx-auto grid min-h-[calc(100vh-64px)] max-w-6xl items-center gap-12 px-5 py-12 lg:grid-cols-2 lg:px-8">
        <div className="hidden lg:block">
          <div className="mb-6 grid h-12 w-12 place-items-center rounded-2xl bg-blue-600 text-white shadow-lg shadow-blue-600/20">
            <Zap size={22} fill="currentColor" />
          </div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-600">Create your workspace</p>
          <h1 className="mt-4 max-w-lg text-5xl font-black tracking-tight text-slate-950">
            A better way to manage device operations.
          </h1>
          <div className="mt-7 space-y-4 text-slate-600">
            {['Secure, tenant-aware access', 'Unified MTK, SPD, and QCOM workflows', 'Live operation visibility'].map((item) => (
              <div key={item} className="flex items-center gap-3">
                <span className="grid h-7 w-7 place-items-center rounded-full bg-blue-100 text-blue-700"><ShieldCheck size={15} /></span>
                {item}
              </div>
            ))}
          </div>
        </div>

        <div className="mx-auto w-full max-w-md rounded-3xl border border-slate-200 bg-white p-7 shadow-xl shadow-slate-900/5 sm:p-9">
          <div className="mb-7">
            <p className="text-sm font-semibold text-blue-600">Get started</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">Create an account</h2>
            <p className="mt-2 text-sm text-slate-500">Set up your secure workspace in minutes.</p>
          </div>
          <form onSubmit={submit}>
            {[
              { id: 'register-username', label: 'Username', field: 'username', type: 'text', icon: UserRound, autoComplete: 'username' },
              { id: 'register-email', label: 'Email', field: 'email', type: 'email', icon: Mail, autoComplete: 'email' },
              { id: 'register-password', label: 'Password', field: 'password', type: showPassword ? 'text' : 'password', icon: LockKeyhole, autoComplete: 'new-password' },
              { id: 'register-confirm', label: 'Confirm password', field: 'confirmPassword', type: showPassword ? 'text' : 'password', icon: LockKeyhole, autoComplete: 'new-password' },
            ].map(({ id, label, field, type, icon: Icon, autoComplete }) => (
              <div key={field} className="mb-4">
                <label htmlFor={id} className="mb-2 block text-sm font-semibold text-slate-700">{label}</label>
                <div className="relative">
                  <Icon className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
                  <input
                    id={id}
                    type={type}
                    autoComplete={autoComplete}
                    value={form[field]}
                    onChange={update(field)}
                    className="h-12 w-full rounded-xl border border-slate-300 pl-11 pr-12 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10"
                    required
                    minLength={field === 'password' ? 8 : undefined}
                    placeholder={label}
                  />
                  {(field === 'password' || field === 'confirmPassword') && (
                    <button
                      type="button"
                      onClick={() => setShowPassword((value) => !value)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 rounded-md p-1 text-slate-400 hover:text-slate-700"
                      aria-label={showPassword ? 'Hide passwords' : 'Show passwords'}
                    >
                      {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                    </button>
                  )}
                </div>
              </div>
            ))}
            {error && <div role="alert" className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
            <button
              type="submit"
              disabled={loading}
              className="h-12 w-full rounded-xl bg-blue-600 font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? 'Creating account...' : 'Create account'}
            </button>
          </form>
          <p className="mt-7 text-center text-sm text-slate-500">
            Already have an account? <Link to="/login" className="font-semibold text-blue-600 hover:text-blue-700">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
