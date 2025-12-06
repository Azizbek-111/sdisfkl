import { useParams, Link } from 'react-router-dom'
import { QrCode, Copy, Check, ExternalLink, Sparkles } from 'lucide-react'
import { useState } from 'react'

export default function QRLanding() {
  const { qrCodeId } = useParams<{ qrCodeId: string }>()
  const [copied, setCopied] = useState(false)

  const fullLink = `${window.location.origin}/qr/${qrCodeId}`

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(fullLink)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch (err) {
      console.error('Failed to copy:', err)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-6 gradient-mesh">
      <div className="w-full max-w-md">
        <div className="card animate-scale-in text-center">
          {/* Icon */}
          <div className="w-20 h-20 mx-auto mb-6 rounded-2xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-xl shadow-indigo-500/30 animate-bounce-subtle">
            <QrCode size={40} className="text-white" />
          </div>

          {/* Title */}
          <h1 className="text-2xl font-bold mb-2">Campaign QR Code</h1>
          <p className="text-gray-500 dark:text-gray-400 mb-6">
            Copy this link and paste it in the app to join the campaign
          </p>

          {/* Link Display */}
          <div className="p-4 rounded-xl bg-gray-50 dark:bg-gray-700/50 border border-gray-200 dark:border-gray-600 mb-4">
            <p className="font-mono text-sm break-all text-indigo-600 dark:text-indigo-400">
              {fullLink}
            </p>
          </div>

          {/* Copy Button */}
          <button
            onClick={handleCopy}
            className={`w-full py-4 rounded-xl font-semibold flex items-center justify-center gap-3 transition-all mb-4 ${
              copied
                ? 'bg-emerald-500 text-white'
                : 'bg-gradient-to-r from-indigo-500 to-purple-500 text-white hover:shadow-lg hover:shadow-indigo-500/30 hover:-translate-y-0.5'
            }`}
          >
            {copied ? (
              <>
                <Check size={22} className="animate-scale-in" />
                Link Copied!
              </>
            ) : (
              <>
                <Copy size={22} />
                Copy Link
              </>
            )}
          </button>

          {/* Instructions */}
          <div className="p-4 rounded-xl bg-gradient-to-br from-amber-50 to-orange-50 dark:from-amber-900/20 dark:to-orange-900/20 border border-amber-200 dark:border-amber-800/50 mb-6 text-left">
            <p className="font-semibold text-amber-800 dark:text-amber-200 mb-2">Next Steps:</p>
            <ol className="text-sm text-amber-700 dark:text-amber-300 space-y-1 list-decimal list-inside">
              <li>Copy the link above</li>
              <li>Open the UGC Hub app</li>
              <li>Go to "Join Campaign" and paste the link</li>
            </ol>
          </div>

          {/* App Links */}
          <div className="space-y-3">
            <Link
              to="/customer/scan"
              className="btn btn-secondary w-full flex items-center justify-center gap-2"
            >
              <ExternalLink size={18} />
              Open in App
            </Link>

            <p className="text-sm text-gray-500 dark:text-gray-400">
              Don't have an account?{' '}
              <Link to="/register" className="text-indigo-600 dark:text-indigo-400 font-semibold hover:underline">
                Sign up
              </Link>
            </p>
          </div>

          {/* Branding */}
          <div className="mt-8 pt-6 border-t border-gray-100 dark:border-gray-700 flex items-center justify-center gap-2">
            <Sparkles size={18} className="text-indigo-500" />
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400">UGC Hub</span>
          </div>
        </div>
      </div>
    </div>
  )
}
