import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';
import { io } from 'socket.io-client';
import { useAuth } from '../../context/auth.js';
import { appConfig } from '../../config/app.js';

export default function CustomerDashboard() {
  const { user } = useAuth();
  const [ops, setOps] = useState([]);

  useEffect(() => {
    api.get('/operations/mine').then(r => setOps(r.data)).catch(()=>{});

    const socket = io(appConfig.socketUrl || undefined, { auth: { token: localStorage.getItem('token') } });
    socket.on('operation:update', (p) => setOps(prev => [p, ...prev]));
    socket.on('operation:progress', (p) => {
      setOps(prev => prev.map(o => o.id === p.operationId ? { ...o, progress_pct: p.progressPct } : o));
    });
    socket.on('operation:complete', (p) => {
      setOps(prev => prev.map(o => o.id === p.operationId ? { ...o, status: p.status } : o));
    });
    return () => socket.disconnect();
  }, [user]);

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-6">My Dashboard</h1>
      <div className="card">
        <h2 className="font-bold mb-4">Live operations</h2>
        {ops.length === 0 && <div className="text-gray-500 text-sm">No operations yet.</div>}
        <div className="space-y-3">
          {ops.map(o => (
            <div key={o.id} className="border rounded-lg p-3">
              <div className="flex justify-between text-sm">
                <span className="font-medium">#{o.id} · {o.engine} {o.mode}</span>
                <span>{o.status}</span>
              </div>
              {typeof o.progress_pct === 'number' && (
                <div className="mt-2 h-2 bg-gray-100 rounded">
                  <div className="h-2 bg-brand-600 rounded transition-all" style={{ width: `${o.progress_pct}%` }} />
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
