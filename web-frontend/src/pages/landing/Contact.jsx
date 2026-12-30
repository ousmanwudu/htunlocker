import { useState } from 'react';
import { api } from '../../api/client.js';

export default function Contact() {
  const [f, setF] = useState({ name:'', email:'', subject:'', message:'' });
  const [done, setDone] = useState(false);
  const [err, setErr] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setErr(null);
    try {
      await api.post('/contact', f);
      setDone(true);
      setF({ name:'', email:'', subject:'', message:'' });
    } catch (e) {
      setErr(e.response?.data?.error || 'Failed');
    }
  };

  if (done) return (
    <div className="max-w-xl mx-auto px-4 py-16 text-center">
      <div className="text-5xl mb-2">✅</div>
      <h2 className="text-2xl font-bold">Thanks! We'll be in touch.</h2>
    </div>
  );

  return (
    <div className="max-w-xl mx-auto px-4 py-16">
      <h1 className="text-3xl font-bold mb-6">Contact us</h1>
      <form onSubmit={submit} className="space-y-4">
        <div><label className="label">Name</label>
          <input className="input" value={f.name} onChange={e=>setF({...f,name:e.target.value})} required /></div>
        <div><label className="label">Email</label>
          <input type="email" className="input" value={f.email} onChange={e=>setF({...f,email:e.target.value})} required /></div>
        <div><label className="label">Subject</label>
          <input className="input" value={f.subject} onChange={e=>setF({...f,subject:e.target.value})} /></div>
        <div><label className="label">Message</label>
          <textarea rows="5" className="input" value={f.message} onChange={e=>setF({...f,message:e.target.value})} required /></div>
        {err && <div className="text-red-600 text-sm">{err}</div>}
        <button className="btn-primary w-full">Send message</button>
      </form>
    </div>
  );
}