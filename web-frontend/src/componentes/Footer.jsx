export default function Footer() {
  return (
    <footer className="mt-24 border-t border-gray-100 bg-white">
      <div className="max-w-7xl mx-auto px-4 py-10 grid md:grid-cols-4 gap-8 text-sm">
        <div>
          <div className="text-lg font-bold text-brand-700 mb-2">⚡ FlashPlatform</div>
          <p className="text-gray-500">Professional mobile flashing solution for MTK, SPD, and QCOM.</p>
        </div>
        <div>
          <div className="font-semibold mb-2">Product</div>
          <ul className="space-y-1 text-gray-600">
            <li><a href="/downloads">Downloads</a></li>
            <li><a href="/blogs">Blog</a></li>
            <li><a href="/about">About</a></li>
          </ul>
        </div>
        <div>
          <div className="font-semibold mb-2">Support</div>
          <ul className="space-y-1 text-gray-600">
            <li><a href="/contact">Contact</a></li>
            <li><a href="/docs">Docs</a></li>
          </ul>
        </div>
        <div>
          <div className="font-semibold mb-2">Legal</div>
          <ul className="space-y-1 text-gray-600">
            <li>Terms</li>
            <li>Privacy</li>
          </ul>
        </div>
      </div>
      <div className="text-center text-xs text-gray-400 py-4 border-t border-gray-100">
        © {new Date().getFullYear()} FlashPlatform. All rights reserved.
      </div>
    </footer>
  );
}