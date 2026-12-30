import { appConfig } from '../../config/app.js';

export default function Downloads() {
  const os = [
    { name: 'Windows', icon: '🪟', file: `${appConfig.name}-Setup.exe`, size: '112 MB' },
    { name: 'macOS', icon: '🍎', file: `${appConfig.name}.dmg`, size: '98 MB' },
    { name: 'Linux', icon: '🐧', file: `${appConfig.name}.AppImage`, size: '104 MB' },
  ];
  return (
    <div className="max-w-5xl mx-auto px-4 py-16">
      <h1 className="text-3xl font-bold mb-2">Download {appConfig.name} Desktop</h1>
      <p className="text-gray-600 mb-8">Choose your platform. All builds signed and auto-update enabled.</p>
      <div className="grid md:grid-cols-3 gap-4">
        {os.map((o) => (
          <div key={o.name} className="card text-center">
            <div className="text-4xl mb-2">{o.icon}</div>
            <div className="font-semibold">{o.name}</div>
            <div className="text-xs text-gray-500 mt-1">{o.file} · {o.size}</div>
            <button className="btn-primary w-full mt-4">Download</button>
          </div>
        ))}
      </div>
    </div>
  );
}