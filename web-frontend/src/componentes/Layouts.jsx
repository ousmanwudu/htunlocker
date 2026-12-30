import { Activity, Download, FileText, LayoutDashboard, ListChecks, Menu, PackageSearch, ShoppingCart, X, Zap } from 'lucide-react';
import { useState } from 'react';
import { Link, Navigate, NavLink, Outlet } from 'react-router-dom';
import Navbar from './Navbar.jsx';
import Footer from './Footer.jsx';
import { useAuth } from '../context/auth.js';
import { appConfig } from '../config/app.js';

export function PublicLayout() {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />
      <main className="flex-1"><Outlet /></main>
      <Footer />
    </div>
  );
}

export function ProtectedRoute({ adminOnly = false }) {
  const { user, isAdmin } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (adminOnly && !isAdmin) return <Navigate to="/app" replace />;
  return <Outlet />;
}

export function AppLayout() {
  const { user, isAdmin, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const base = isAdmin ? '/admin' : '/app';
  const links = isAdmin
    ? [
        { to: '/admin', label: 'Overview', icon: LayoutDashboard, end: true },
        { to: '/admin/orders', label: 'Orders', icon: ShoppingCart },
        { to: '/admin/licenses', label: 'Licenses', icon: PackageSearch },
        { to: '/admin/users', label: 'Users', icon: Activity },
        { to: '/admin/blogs', label: 'Blogs', icon: FileText },
        { to: '/admin/downloads', label: 'Downloads', icon: Download },
      ]
    : [
        { to: '/app', label: 'Overview', icon: LayoutDashboard, end: true },
        { to: '/app/history', label: 'Operations', icon: ListChecks },
        { to: '/app/orders', label: 'Orders', icon: ShoppingCart },
      ];

  const navLinkClass = ({ isActive }) =>
    `flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold transition ${
      isActive ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20' : 'text-slate-500 hover:bg-slate-100 hover:text-slate-950'
    }`;

  return (
    <div className="min-h-screen bg-slate-100">
      {open && <button className="fixed inset-0 z-40 bg-slate-950/40 lg:hidden" onClick={() => setOpen(false)} aria-label="Close navigation" />}
      <aside className={`fixed inset-y-0 left-0 z-50 flex w-72 flex-col border-r border-slate-200 bg-white transition-transform lg:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex h-20 items-center justify-between px-5">
          <Link to={base} className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-blue-600 text-white">
              <Zap size={19} fill="currentColor" />
            </span>
            <div>
              <div className="font-black tracking-tight">{appConfig.name}</div>
              <div className="text-xs text-slate-500">{isAdmin ? 'Admin workspace' : 'Service workspace'}</div>
            </div>
          </Link>
          <button className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden" onClick={() => setOpen(false)} aria-label="Close navigation"><X size={20} /></button>
        </div>
        <nav className="flex-1 space-y-1 px-4 py-5">
          {links.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={navLinkClass} onClick={() => setOpen(false)}>
              <Icon size={18} /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-slate-200 p-4">
          <div className="mb-3 rounded-xl bg-slate-50 p-3">
            <div className="truncate text-sm font-semibold">{user?.username}</div>
            <div className="mt-0.5 text-xs capitalize text-slate-500">{user?.role}</div>
          </div>
          <button onClick={logout} className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
            Sign out
          </button>
        </div>
      </aside>
      <div className="lg:pl-72">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 px-5 backdrop-blur-xl">
          <div className="flex items-center gap-3">
            <button className="grid h-10 w-10 place-items-center rounded-lg text-slate-600 hover:bg-slate-100 lg:hidden" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu size={20} /></button>
            <div>
              <div className="text-sm font-bold">{isAdmin ? 'Administration' : 'Device services'}</div>
              <div className="text-xs text-slate-500">{appConfig.subtitle}</div>
            </div>
          </div>
          <div className="hidden items-center gap-2 rounded-full bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700 sm:flex">
            <span className="h-2 w-2 rounded-full bg-emerald-500" /> Workspace ready
          </div>
        </header>
        <main className="min-h-[calc(100vh-64px)]"><Outlet /></main>
      </div>
    </div>
  );
}