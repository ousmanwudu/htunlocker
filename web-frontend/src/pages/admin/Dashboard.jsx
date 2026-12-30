import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';
import { io } from 'socket.io-client';
import { useAuth } from '../../context/auth.js';
import { appConfig } from '../../config/app.js';

export default function AdminDashboard() {
  const { user } = useAuth();
  const [ops, setOps] = useState([]);
  const [stats, setStats] = useState({ total: 0, running: 0, done: 0, failed: 0 });
  const [online, setOnline] = useState(0);

  useEffect(() => {
    api.get('/operations').then(r => {
      setOps(r.data);
      const s = r.data.reduce((a, o) => {
        a.total++;
        if (o.status === 'running') a.running++;
        if (o.status === 'done') a.done++;
        if (o.status === 'failed') a.failed++;
        return a;
      }, { total:0, running:0, done:0, failed:0 });
      setStats(s);
    }).catch(()=>{});

    const socket = io(appConfig.socketUrl || undefined, { auth: { token: localStorage.getItem('token') } });
    socket.on('operation:update', (p) => setOps(prev => [p, ...prev].slice(0, 200)));
    socket.on('operation:progress', (p) => {
      setOps(prev => prev.map(o => o.id === p.operationId ? { ...o, progress_pct: p.progressPct } : o));
    });
    socket.on('operation:complete', (p) => {
      setOps(prev => prev.map(o => o.id === p.operationId ? { ...o, status: p.status } : o));
    });
    socket.on('device:online', () => setOnline(c => c + 1));
    return () => socket.disconnect();
  }, [user]);

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-8">
      <h1 className="text-3xl font-bold">Admin Dashboard</h1>

      <div className="grid md:grid-cols-4 gap-4">
        {[
          { label:'Total ops', value: stats.total, color:'text-gray-900' },
          { label:'Running', value: stats.running, color:'text-blue-600' },
          { label:'Done', value: stats.done, color:'text-green-600' },
          { label:'Failed', value: stats.failed, color:'text-red-600' },
        ].map(s => (
          <div key={s.label} className="card">
            <div className="text-sm text-gray-500">{s.label}</div>
            <div className={`text-3xl font-bold ${s.color}`}>{s.value}</div>
          </div>
        ))}
      </div>

      <div className="card">
        <div className="flex justify-between mb-4">
          <h2 className="text-xl font-bold">Recent operations</h2>
          <span className="text-xs text-gray-500">Desktop online: {online}</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-gray-500 border-b">
              <tr>
                <th className="py-2">ID</th>
                <th>Engine</th>
                <th>Mode</th>
                <th>Status</th>
                <th>Firmware</th>
                <th>Device</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {ops.map(o => (
                <tr key={o.id} className="border-b hover:bg-gray-50">
                  <td className="py-2">{o.id}</td>
                  <td>{o.engine}</td>
                  <td>{o.mode}</td>
                  <td>
                    <span className={`px-2 py-0.5 rounded text-xs ${
                      o.status === 'running' ? 'bg-blue-100 text-blue-700'
                      : o.status === 'done' ? 'bg-green-100 text-green-700'
                      : o.status === 'failed' ? 'bg-red-100 text-red-700'
                      : 'bg-gray-100 text-gray-700'
                    }`}>{o.status}</span>
                  </td>
                  <td>{o.firmware_name || '—'}</td>
                  <td>{o.device_serial || '—'}</td>
                  <td>{new Date(o.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
