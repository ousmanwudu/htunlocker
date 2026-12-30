import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';

export default function CustomerHistory() {
  const [ops, setOps] = useState([]);
  useEffect(() => { api.get('/operations/mine').then(r => setOps(r.data)).catch(()=>{}); }, []);
  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-6">History</h1>
      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-gray-500 border-b">
            <tr><th className="py-2">ID</th><th>Engine</th><th>Mode</th><th>Firmware</th><th>Device</th><th>Status</th><th>Date</th></tr>
          </thead>
          <tbody>
            {ops.map(o => (
              <tr key={o.id} className="border-b">
                <td className="py-2">{o.id}</td>
                <td>{o.engine}</td>
                <td>{o.mode}</td>
                <td>{o.firmware_name || '—'}</td>
                <td>{o.device_serial || '—'}</td>
                <td>{o.status}</td>
                <td>{new Date(o.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}