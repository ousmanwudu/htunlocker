import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';

export default function AdminLicenses() {
  const [rows, setRows] = useState([]);
  useEffect(() => { api.get('/licenses').then(r => setRows(r.data)); }, []);
  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-6">Licenses</h1>
      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-gray-500 border-b">
            <tr><th className="py-2">ID</th><th>User</th><th>Plan</th><th>Credits</th><th>Status</th><th>Expires</th></tr>
          </thead>
          <tbody>
            {rows.map(l => (
              <tr key={l.id} className="border-b">
                <td className="py-2">{l.id}</td>
                <td>{l.username}</td>
                <td>{l.plan}</td>
                <td>{l.credits_used}/{l.credits}</td>
                <td>{l.status}</td>
                <td>{l.expires_at ? new Date(l.expires_at).toLocaleDateString() : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}