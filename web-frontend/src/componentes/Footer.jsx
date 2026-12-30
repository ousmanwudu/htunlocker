import { Zap } from 'lucide-react';
import { Link } from 'react-router-dom';
import { appConfig } from '../config/app.js';

export default function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-slate-950 text-slate-300">
      <div className="mx-auto grid max-w-7xl gap-10 px-5 py-14 text-sm sm:grid-cols-2 lg:grid-cols-4 lg:px-8">
        <div>
          <Link to="/" className="flex items-center gap-2 text-lg font-black text-white">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-blue-600"><Zap size={17} fill="currentColor" /></span>
            {appConfig.name}
          </Link>
          <p className="mt-4 max-w-xs leading-6 text-slate-400">{appConfig.subtitle}</p>
        </div>
        <div>
          <div className="mb-3 font-semibold text-white">Product</div>
          <ul className="space-y-2 text-slate-400">
            <li><Link to="/downloads" className="hover:text-white">Downloads</Link></li>
            <li><Link to="/blogs" className="hover:text-white">Blog</Link></li>
            <li><Link to="/about" className="hover:text-white">About</Link></li>
          </ul>
        </div>
        <div>
          <div className="mb-3 font-semibold text-white">Support</div>
          <ul className="space-y-2 text-slate-400">
            <li><Link to="/contact" className="hover:text-white">Contact</Link></li>
            <li><Link to="/downloads" className="hover:text-white">Desktop app</Link></li>
          </ul>
        </div>
        <div>
          <div className="mb-3 font-semibold text-white">Legal</div>
          <ul className="space-y-2 text-slate-400">
            <li>Terms</li>
            <li>Privacy</li>
          </ul>
        </div>
      </div>
      <div className="border-t border-slate-800 py-5 text-center text-xs text-slate-500">
        © {new Date().getFullYear()} {appConfig.name}. All rights reserved.
      </div>
    </footer>
  );
}