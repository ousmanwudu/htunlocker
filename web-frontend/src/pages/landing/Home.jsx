import { ArrowRight, Check, Cpu, Download, ShieldCheck, TerminalSquare } from 'lucide-react';
import { Link } from 'react-router-dom';

const platforms = [
  {
    name: 'MediaTek',
    shortName: 'MTK',
    description: 'XFlash v5 and XML v6 workflows with exploit integration and resumable operations.',
    icon: Cpu,
  },
  {
    name: 'Unisoc',
    shortName: 'SPD',
    description: 'FDL1 and FDL2 loading, PAC packaging, and controlled service workflows.',
    icon: TerminalSquare,
  },
  {
    name: 'Qualcomm',
    shortName: 'QCOM',
    description: 'Firehose v1-v3 operations with sector-aware resume and validation.',
    icon: ShieldCheck,
  },
];

const benefits = [
  'Unified device workflows',
  'Tenant-aware access control',
  'Live operation monitoring',
  'Auditable action history',
];

export default function Home() {
  return (
    <div className="overflow-hidden bg-white text-slate-950">
      <section className="relative isolate">
        <div className="absolute inset-0 -z-10 bg-[radial-gradient(circle_at_top_right,_rgba(37,99,235,0.15),_transparent_34%),radial-gradient(circle_at_bottom_left,_rgba(14,165,233,0.12),_transparent_30%)]" />
        <div className="mx-auto grid min-h-[680px] max-w-7xl items-center gap-14 px-5 py-20 lg:grid-cols-[1.08fr_0.92fr] lg:px-8">
          <div>
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-3 py-1.5 text-sm font-semibold text-blue-700">
              <span className="h-2 w-2 rounded-full bg-blue-500" />
              Professional device service platform
            </div>
            <h1 className="max-w-3xl text-5xl font-black tracking-[-0.05em] text-slate-950 sm:text-6xl lg:text-7xl">
              Repair workflows,
              <span className="block text-blue-600">built for control.</span>
            </h1>
            <p className="mt-7 max-w-2xl text-lg leading-8 text-slate-600">
              A secure, unified platform for flashing, unlocking, and restoring MTK,
              Unisoc, and Qualcomm devices.
            </p>
            <div className="mt-9 flex flex-col gap-3 sm:flex-row">
              <Link
                to="/register"
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-6 py-3.5 font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:bg-blue-700"
              >
                Create workspace <ArrowRight size={18} />
              </Link>
              <Link
                to="/downloads"
                className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-6 py-3.5 font-semibold text-slate-800 transition hover:border-slate-400 hover:bg-slate-50"
              >
                <Download size={18} /> Download desktop
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-3 text-sm text-slate-600">
              {benefits.map((benefit) => (
                <span key={benefit} className="inline-flex items-center gap-2">
                  <Check size={16} className="text-blue-600" /> {benefit}
                </span>
              ))}
            </div>
          </div>

          <div className="relative mx-auto w-full max-w-xl">
            <div className="absolute -inset-6 rounded-[2.5rem] bg-blue-100/70 blur-2xl" />
            <div className="relative overflow-hidden rounded-3xl border border-slate-200 bg-slate-950 p-5 shadow-2xl">
              <div className="mb-5 flex items-center justify-between">
                <div className="flex gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-red-400" />
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
                </div>
                <span className="text-xs font-medium text-slate-400">Operation monitor</span>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Current task</p>
                    <p className="mt-2 font-semibold text-white">Firmware flash</p>
                    <p className="mt-1 text-sm text-slate-400">MTK · XFlash v6</p>
                  </div>
                  <span className="rounded-full bg-emerald-400/10 px-2.5 py-1 text-xs font-semibold text-emerald-300">
                    Running
                  </span>
                </div>
                <div className="mt-7">
                  <div className="mb-2 flex justify-between text-xs text-slate-400">
                    <span>Writing partition</span>
                    <span>72%</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                    <div className="h-full w-[72%] rounded-full bg-blue-500" />
                  </div>
                </div>
              </div>
              <div className="mt-4 grid grid-cols-3 gap-3">
                {['Device', 'Progress', 'Elapsed'].map((label, index) => (
                  <div key={label} className="rounded-xl border border-slate-800 bg-slate-900 p-3">
                    <p className="text-xs text-slate-500">{label}</p>
                    <p className="mt-1 text-sm font-semibold text-white">
                      {['Connected', '72%', '04:18'][index]}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="border-y border-slate-200 bg-slate-50 py-20">
        <div className="mx-auto max-w-7xl px-5 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-600">One platform</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">Every major chipset workflow</h2>
            <p className="mt-4 text-slate-600">
              Purpose-built engines behind one consistent, observable interface.
            </p>
          </div>
          <div className="mt-12 grid gap-5 md:grid-cols-3">
            {platforms.map(({ name, shortName, description, icon: Icon }) => (
              <article key={name} className="group rounded-2xl border border-slate-200 bg-white p-7 shadow-sm transition hover:-translate-y-1 hover:border-blue-200 hover:shadow-xl">
                <div className="flex items-center justify-between">
                  <div className="grid h-12 w-12 place-items-center rounded-xl bg-blue-50 text-blue-600">
                    <Icon size={23} />
                  </div>
                  <span className="text-xs font-bold tracking-widest text-slate-400">{shortName}</span>
                </div>
                <h3 className="mt-6 text-xl font-bold">{name}</h3>
                <p className="mt-3 leading-7 text-slate-600">{description}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-5 py-20 lg:px-8">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-600">Built for teams</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">
              Operational confidence from start to finish
            </h2>
            <p className="mt-5 leading-7 text-slate-600">
              Give technicians a focused workflow while administrators retain visibility,
              access control, and a complete operation trail.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {['Secure session handling', 'Live operation updates', 'Role-based access', 'Complete audit trail'].map((item) => (
              <div key={item} className="rounded-xl border border-slate-200 p-5">
                <Check size={18} className="text-blue-600" />
                <p className="mt-3 font-semibold">{item}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
