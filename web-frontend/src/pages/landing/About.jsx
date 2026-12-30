import { appConfig } from '../../config/app.js';

export default function About() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-16">
      <h1 className="text-3xl font-bold mb-4">About {appConfig.name}</h1>
      <p className="text-gray-700 leading-relaxed mb-4">
        {appConfig.name} is a cross-vendor flashing toolkit designed for repair shops,
        refurbishers, and enterprise customers who need reliable, auditable mobile
        flashing workflows.
      </p>
      <p className="text-gray-700 leading-relaxed">
        Our platform unifies MediaTek, Unisoc/Spreadtrum, and Qualcomm flashing engines
        behind a single API, with tenant isolation, audit trails, and live operation
        monitoring.
      </p>
    </div>
  );
}