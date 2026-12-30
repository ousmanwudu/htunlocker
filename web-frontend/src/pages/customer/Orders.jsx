import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';

export default function CustomerOrders() {
  const [orders, setOrders] = useState([]);
  const load = () => api.get('/orders/mine').then(r => setOrders(r.data));
  useEffect(() => { load(); }, []);

  const buy = async (plan, cents) => {
    await api.post('/orders', { plan, amount_cents: cents });
    load();
  };

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 space-y-8">
      <div>
        <h1 className="text-3xl font-bold mb-4">Plans</h1>
        <div className="grid md:grid-cols-3 gap-4">
          {[
            { name:'basic', price: 999 },
            { name:'pro', price: 4999 },
            { name:'enterprise', price: 19999 },
          ].map(p => (
            <div key={p.name} className="card text-center">
              <div className="text-lg font-bold capitalize">{p.name}</div>
              <div className="text-3xl font-extrabold my-2">${(p.price/100).toFixed(0)}</div>
              <button className="btn-primary w-full" onClick={() => buy(p.name, p.price)}>
                Buy
              </button>
            </div>
          ))}
        </div>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">My orders</h2>
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-gray-500 border-b">
              <tr><th className="py-2">Order</th><th>Plan</th><th>Amount</th><th>Status</th><th>Date</th></tr>
            </thead>
            <tbody>
              {orders.map(o => (
                <tr key={o.id} className="border-b">
                  <td className="py-2 font-mono text-xs">{o.order_no}</td>
                  <td>{o.plan}</td>
                  <td>${(o.amount_cents/100).toFixed(2)}</td>
                  <td>{o.status}</td>
                  <td>{new Date(o.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}