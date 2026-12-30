import { Link } from 'react-router-dom';

export default function Home() {
  return (
    <div>
      <section className="max-w-7xl mx-auto px-4 py-20 md:py-28 text-center">
        <span className="inline-block bg-brand-50 text-brand-700 text-xs font-semibold px-3 py-1 rounded-full mb-4">
          MTK · SPD · QCOM
        </span>
        <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight">
          Flash. Unlock. <span className="text-brand-600">Restore.</span>
        </h1>
        <p className="mt-4 text-gray-600 max-w-2xl mx-auto">
          Professional mobile flashing platform for MediaTek, Unisoc/Spreadtrum and Qualcomm devices.
        </p>
        <div className="mt-8 flex gap-3 justify-center">
          <Link to="/register" className="btn-primary">Start Free</Link>
          <Link to="/downloads" className="btn-ghost">Download desktop</Link>
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-4 grid md:grid-cols-3 gap-6">
        {[
          { t:'MTK BROM', d:'XFlash v5 & XML v6 support with exploit integration.' },
          { t:'SPD FDL', d:'FDL1/FDL2 custom loaders and PAC packaging.' },
          { t:'QCOM EDL', d:'Firehose v1/v2/v3 with sector resume support.' },
        ].map((f) => (
          <div key={f.t} className="card">
            <div className="text-brand-600 font-semibold mb-1">{f.t}</div>
            <p className="text-gray-600 text-sm">{f.d}</p>
          </div>
        ))}
      </section>
    </div>
  );
}