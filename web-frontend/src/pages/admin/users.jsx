import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';

export default function AdminUsers() {
  const [rows, setRows] = useState([]);
  const load = () => api.get('/users').then(r => setRows(r.data));
  useEffect(() => { load(); }, []);

  const toggle = async (id) => { await api.patch(`/users/${id}/toggle`); load(); };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-6">Users</h1>
      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-gray-500 border-b">
            <tr><th className="py-2">ID</th><th>Username</th><th>Email</th><th>Role</th><th>Active</th><th>Created</th></tr>
          </thead>
          <tbody>
            {rows.map(u => (
              <tr key={u.id} className="border-b">
                <td className="py-2">{u.id}</td>
                <td>{u.username}</td>
                <td>{u.email}</td>
                <td>{u.role}</td>
                <td>
                  <button onClick={() => toggle(u.id)}
                    className={`px-2 py-0.5 rounded text-xs ${
                      u.is_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                    }`}>
                    {u.is_active ? 'active' : 'disabled'}
                  </button>
                </td>
                <td>{new Date(u.created_at).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}