import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';

export default function Navbar() {
  const { user, logout, isAdmin } = useAuth();
  const nav = useNavigate();

  const linkCls = ({ isActive }) =>
    `px-3 py-2 rounded-lg text-sm font-medium ${
      isActive ? 'bg-brand-50 text-brand-700' : 'text-gray-700 hover:bg-gray-100'
    }`;

  return (
    <header className="sticky top-0 z-40 bg-white/80 backdrop-blur border-b border-gray-100">
      <div className="max-w-7xl mx-auto flex items-center justify-between px-4 h-16">
        <Link to="/" className="text-xl font-bold text-brand-700">⚡ FlashPlatform</Link>
        <nav className="hidden md:flex items-center gap-2">
          <NavLink to="/" className={linkCls} end>Home</NavLink>
          <NavLink to="/downloads" className={linkCls}>Downloads</NavLink>
          <NavLink to="/blogs" className={linkCls}>Blog</NavLink>
          <NavLink to="/about" className={linkCls}>About</NavLink>
          <NavLink to="/contact" className={linkCls}>Contact</NavLink>
        </nav>
        <div className="flex items-center gap-2">
          {user ? (
            <>
              <Link to={isAdmin ? '/admin' : '/app'} className="btn-ghost text-sm">
                {isAdmin ? 'Admin' : 'Dashboard'}
              </Link>
              <button
                onClick={() => { logout(); nav('/'); }}
                className="btn-ghost text-sm"
              >Logout</button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn-ghost text-sm">Sign in</Link>
              <Link to="/register" className="btn-primary text-sm">Get started</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}