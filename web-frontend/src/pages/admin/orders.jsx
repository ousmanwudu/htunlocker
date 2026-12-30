import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';

export default function AdminOrders() {
  const [orders, setOrders] = useState([]);
  const load = () => api.get('/orders').then(r => setOrders(r.data));
  useEffect(() => { load(); }, []);

  const markPaid = async (id) => {
    await api.patch(`/orders/${id}/paid`);
    load();
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-6">Orders</h1>
      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-gray-500 border-b">
            <tr>
              <th className="py-2">Order</th>
              <th>User</th>
              <th>Plan</th>
              <th>Amount</th>
              <th>Status</th>
              <th>Created</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {orders.map(o => (
              <tr key={o.id} className="border-b">
                <td className="py-2 font-mono text-xs">{o.order_no}</td>
                <td>{o.username}</td>
                <td>{o.plan}</td>
                <td>${(o.amount_cents/100).toFixed(2)}</td>
                <td>
                  <span className={`px-2 py-0.5 rounded text-xs ${
                    o.status === 'paid' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'
                  }`}>{o.status}</span>
                </td>
                <td>{new Date(o.created_at).toLocaleDateString()}</td>
                <td>
                  {o.status !== 'paid' && (
                    <button onClick={() => markPaid(o.id)} className="text-brand-600 text-xs">
                      Mark paid
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}