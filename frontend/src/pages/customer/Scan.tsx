import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { qrApi, affiliatesApi, CampaignQRInfo } from '../../services/api'
import { useAuth } from '../../contexts/AuthContext'
import { QrCode, CheckCircle, DollarSign, Eye, Users, Sparkles, X, Store, Hash, FileText, Zap, PartyPopper, Link2, ClipboardPaste } from 'lucide-react'

export default function CustomerScan() {
  const navigate = useNavigate()
  const { isAuthenticated } = useAuth()

  const [pastedLink, setPastedLink] = useState('')
  const [campaignInfo, setCampaignInfo] = useState<CampaignQRInfo | null>(null)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const [showConfetti, setShowConfetti] = useState(false)
  const [currentQrCode, setCurrentQrCode] = useState('')

  // Check for pending QR code after login
  useEffect(() => {
    if (isAuthenticated) {
      const pendingQR = localStorage.getItem('pendingQRCode')
      if (pendingQR) {
        localStorage.removeItem('pendingQRCode')
        setCurrentQrCode(pendingQR)
        handleLookup(pendingQR)
      }
    }
  }, [isAuthenticated])

  const lookupMutation = useMutation({
    mutationFn: (code: string) => qrApi.getCampaignByQR(code),
    onSuccess: (response) => {
      setCampaignInfo(response.data)
      setError('')
    },
    onError: () => {
      setError('Invalid QR code. Campaign not found or expired.')
      setCampaignInfo(null)
    },
  })

  const linkMutation = useMutation({
    mutationFn: (code: string) => affiliatesApi.createLink(code),
    onSuccess: () => {
      setSuccess(true)
      setShowConfetti(true)
      setTimeout(() => {
        navigate('/customer')
      }, 3000)
    },
    onError: () => {
      setError('Failed to join campaign. Please try again.')
    },
  })

  // Extract QR code ID from various URL formats or direct code
  const extractQRCode = (input: string): string | null => {
    const trimmed = input.trim()

    // Try to match /qr/{code} pattern in URL
    const urlMatch = trimmed.match(/\/qr\/([a-zA-Z0-9_-]+)/)
    if (urlMatch) {
      return urlMatch[1]
    }

    // Try to match camp_ prefix (direct code)
    if (trimmed.startsWith('camp_')) {
      return trimmed
    }

    // Check if it's a full URL and try to extract
    try {
      const url = new URL(trimmed)
      const pathMatch = url.pathname.match(/\/qr\/([a-zA-Z0-9_-]+)/)
      if (pathMatch) {
        return pathMatch[1]
      }
    } catch {
      // Not a valid URL, might be a direct code
    }

    // Return as-is if it looks like a code (alphanumeric with underscores/dashes)
    if (/^[a-zA-Z0-9_-]+$/.test(trimmed) && trimmed.length > 5) {
      return trimmed
    }

    return null
  }

  const handleLookup = (code: string) => {
    setError('')
    lookupMutation.mutate(code)
  }

  const handlePasteAndLookup = () => {
    const code = extractQRCode(pastedLink)
    if (code) {
      setCurrentQrCode(code)
      handleLookup(code)
    } else {
      setError('Could not find a valid campaign code in the pasted link. Please make sure you copied the full link.')
    }
  }

  const handlePasteFromClipboard = async () => {
    try {
      const text = await navigator.clipboard.readText()
      setPastedLink(text)

      // Auto-lookup if valid
      const code = extractQRCode(text)
      if (code) {
        setCurrentQrCode(code)
        handleLookup(code)
      }
    } catch (err) {
      console.error('Failed to read clipboard:', err)
      setError('Could not read from clipboard. Please paste the link manually.')
    }
  }

  const handleLink = () => {
    if (campaignInfo && currentQrCode) {
      linkMutation.mutate(currentQrCode)
    }
  }

  if (success) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[70vh] relative overflow-hidden">
        {/* Confetti Effect */}
        {showConfetti && (
          <div className="absolute inset-0 pointer-events-none">
            {[...Array(50)].map((_, i) => (
              <div
                key={i}
                className="absolute w-3 h-3 animate-confetti"
                style={{
                  left: `${Math.random() * 100}%`,
                  top: '-10px',
                  backgroundColor: ['#8B5CF6', '#EC4899', '#10B981', '#F59E0B', '#3B82F6'][Math.floor(Math.random() * 5)],
                  borderRadius: Math.random() > 0.5 ? '50%' : '0',
                  animationDelay: `${Math.random() * 2}s`,
                  animationDuration: `${2 + Math.random() * 2}s`,
                }}
              />
            ))}
          </div>
        )}

        {/* Success Content */}
        <div className="relative z-10 text-center animate-scale-in">
          <div className="w-24 h-24 mx-auto mb-6 rounded-full bg-gradient-to-br from-emerald-400 to-teal-500 flex items-center justify-center shadow-2xl shadow-emerald-500/50 animate-bounce-subtle">
            <CheckCircle size={48} className="text-white" />
          </div>

          <div className="flex items-center justify-center gap-2 mb-4">
            <PartyPopper size={24} className="text-amber-500 animate-float" />
            <h2 className="text-2xl font-bold bg-gradient-to-r from-emerald-600 to-teal-600 bg-clip-text text-transparent">
              Successfully Joined!
            </h2>
            <PartyPopper size={24} className="text-amber-500 animate-float" style={{ animationDelay: '0.5s' }} />
          </div>

          <p className="text-gray-600 dark:text-gray-400 mb-2">
            You're now an affiliate for <span className="font-semibold text-gray-900 dark:text-white">{campaignInfo?.cafe_name}</span>
          </p>
          <p className="text-sm text-gray-500">Redirecting to your dashboard...</p>

          <div className="mt-6 flex justify-center gap-1">
            {[0, 1, 2].map((i) => (
              <div
                key={i}
                className="w-2 h-2 rounded-full bg-emerald-500 animate-bounce"
                style={{ animationDelay: `${i * 0.15}s` }}
              />
            ))}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="animate-fade-in-down">
        <h1 className="text-2xl font-bold mb-1">
          Join Campaign <span className="animate-float inline-block">📱</span>
        </h1>
        <p className="text-gray-500 dark:text-gray-400">
          Paste the QR code link to join a campaign
        </p>
      </div>

      {/* Instructions Card */}
      <div className="card relative overflow-hidden animate-fade-in-up bg-gradient-to-br from-indigo-50 to-purple-50 dark:from-indigo-900/20 dark:to-purple-900/20 border border-indigo-100 dark:border-indigo-800/50">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30 flex-shrink-0">
            <QrCode size={24} className="text-white" />
          </div>
          <div>
            <h3 className="font-semibold text-indigo-900 dark:text-indigo-200 mb-2">How to join a campaign</h3>
            <ol className="text-sm text-indigo-800 dark:text-indigo-300 space-y-1.5 list-decimal list-inside">
              <li>Scan the QR code using your phone's camera</li>
              <li>When the popup appears, <strong>copy the link</strong></li>
              <li>Come back here and paste the link below</li>
            </ol>
          </div>
        </div>
      </div>

      {/* Paste Link Card */}
      <div className="card relative overflow-hidden animate-fade-in-up" style={{ animationDelay: '100ms' }}>
        {/* Decorative Elements */}
        <div className="absolute -top-10 -right-10 w-32 h-32 bg-gradient-to-br from-indigo-500/20 to-purple-500/20 rounded-full blur-2xl" />
        <div className="absolute -bottom-10 -left-10 w-32 h-32 bg-gradient-to-br from-emerald-500/20 to-teal-500/20 rounded-full blur-2xl" />

        <div className="relative">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center">
              <Link2 size={20} className="text-white" />
            </div>
            <div>
              <h3 className="font-semibold">Paste Campaign Link</h3>
              <p className="text-sm text-gray-500 dark:text-gray-400">Paste the link from your QR scan</p>
            </div>
          </div>

          <div className="space-y-3">
            <textarea
              className="input min-h-[80px] font-mono text-sm resize-none"
              placeholder="Paste the link here... (e.g., https://example.com/qr/camp_abc123)"
              value={pastedLink}
              onChange={(e) => setPastedLink(e.target.value)}
            />

            <div className="flex gap-3">
              <button
                onClick={handlePasteFromClipboard}
                className="btn btn-secondary flex-1 flex items-center justify-center gap-2"
              >
                <ClipboardPaste size={18} />
                Paste from Clipboard
              </button>
              <button
                onClick={handlePasteAndLookup}
                disabled={!pastedLink || lookupMutation.isPending}
                className="btn btn-primary flex-1 flex items-center justify-center gap-2"
              >
                {lookupMutation.isPending ? (
                  <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                ) : (
                  <>
                    <Zap size={18} />
                    Find Campaign
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Manual Code Entry */}
      <div className="card animate-fade-in-up" style={{ animationDelay: '150ms' }}>
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-gray-500 to-gray-600 flex items-center justify-center">
            <Hash size={20} className="text-white" />
          </div>
          <div>
            <h3 className="font-semibold">Or enter code directly</h3>
            <p className="text-sm text-gray-500 dark:text-gray-400">If you have just the campaign code</p>
          </div>
        </div>
        <div className="flex gap-3">
          <input
            type="text"
            className="input flex-1 font-mono"
            placeholder="camp_abc123..."
            value={currentQrCode}
            onChange={(e) => setCurrentQrCode(e.target.value)}
          />
          <button
            onClick={() => handleLookup(currentQrCode)}
            disabled={!currentQrCode || lookupMutation.isPending}
            className="btn btn-primary px-6"
          >
            {lookupMutation.isPending ? (
              <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              <Zap size={20} />
            )}
          </button>
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="card bg-gradient-to-r from-red-50 to-rose-50 dark:from-red-900/20 dark:to-rose-900/20 border border-red-200 dark:border-red-800/50 animate-fade-in">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
              <X size={20} className="text-red-600 dark:text-red-400" />
            </div>
            <p className="text-red-700 dark:text-red-400 font-medium">{error}</p>
          </div>
        </div>
      )}

      {/* Campaign Info */}
      {campaignInfo && (
        <div className="card animate-scale-in overflow-hidden">
          {/* Cafe Header with Gradient Background */}
          <div className="relative -mx-5 -mt-5 mb-5 p-6 bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500">
            <div className="absolute inset-0 bg-black/10" />
            <div className="relative flex items-center gap-4">
              {campaignInfo.cafe_logo_url ? (
                <img
                  src={campaignInfo.cafe_logo_url}
                  alt={campaignInfo.cafe_name}
                  className="w-16 h-16 rounded-2xl object-cover ring-4 ring-white/30 shadow-xl"
                />
              ) : (
                <div className="w-16 h-16 rounded-2xl bg-white/20 backdrop-blur-sm flex items-center justify-center shadow-xl">
                  <Store size={28} className="text-white" />
                </div>
              )}
              <div className="text-white">
                <h3 className="text-xl font-bold">{campaignInfo.cafe_name}</h3>
                {campaignInfo.cafe_city && (
                  <p className="text-white/80 text-sm">
                    📍 {campaignInfo.cafe_city}, {campaignInfo.cafe_country}
                  </p>
                )}
              </div>
            </div>
          </div>

          {/* Campaign Details */}
          <div className="space-y-4">
            <div>
              <h4 className="text-xl font-bold mb-2">{campaignInfo.campaign_title}</h4>
              {campaignInfo.campaign_description && (
                <p className="text-gray-600 dark:text-gray-400">{campaignInfo.campaign_description}</p>
              )}
            </div>

            {/* Pay Rate Card */}
            <div className="relative overflow-hidden p-4 rounded-2xl bg-gradient-to-r from-emerald-500 to-teal-500 text-white">
              <div className="absolute -right-4 -top-4 w-24 h-24 bg-white/10 rounded-full blur-xl" />
              <div className="relative flex items-center gap-4">
                <div className="w-14 h-14 rounded-xl bg-white/20 flex items-center justify-center">
                  <DollarSign size={28} />
                </div>
                <div>
                  <p className="text-white/80 text-sm">Earn per {campaignInfo.views_per_unit.toLocaleString()} views</p>
                  <p className="text-3xl font-bold">${campaignInfo.pay_per_unit}</p>
                </div>
              </div>
            </div>

            {/* Requirements Grid */}
            <div className="grid grid-cols-2 gap-3">
              <div className="p-4 rounded-xl bg-gray-50 dark:bg-gray-700/50 border border-gray-100 dark:border-gray-600">
                <div className="flex items-center gap-2 text-gray-600 dark:text-gray-400 mb-1">
                  <Users size={16} />
                  <span className="text-sm">Min Followers</span>
                </div>
                <p className="font-bold text-lg">{campaignInfo.min_followers || 'None'}</p>
              </div>
              <div className="p-4 rounded-xl bg-gray-50 dark:bg-gray-700/50 border border-gray-100 dark:border-gray-600">
                <div className="flex items-center gap-2 text-gray-600 dark:text-gray-400 mb-1">
                  <Eye size={16} />
                  <span className="text-sm">Platforms</span>
                </div>
                <div className="flex flex-wrap gap-1">
                  {campaignInfo.platforms.map((p, i) => (
                    <span key={i} className="text-lg">
                      {p === 'TIKTOK' ? '🎵' : p === 'INSTAGRAM' ? '📸' : '🎬'}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Hashtags */}
            {campaignInfo.hashtags && campaignInfo.hashtags.length > 0 && (
              <div>
                <p className="text-sm text-gray-500 mb-2">Required Hashtags</p>
                <div className="flex flex-wrap gap-2">
                  {campaignInfo.hashtags.map((tag, i) => (
                    <span
                      key={i}
                      className="px-3 py-1.5 rounded-full bg-gradient-to-r from-indigo-100 to-purple-100 dark:from-indigo-900/30 dark:to-purple-900/30 text-indigo-700 dark:text-indigo-300 text-sm font-medium"
                    >
                      #{tag}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Instructions */}
            {campaignInfo.campaign_instructions && (
              <div className="p-4 rounded-xl bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-900/20 dark:to-indigo-900/20 border border-blue-100 dark:border-blue-800/50">
                <div className="flex items-center gap-2 mb-2">
                  <FileText size={16} className="text-blue-600 dark:text-blue-400" />
                  <span className="font-semibold text-blue-800 dark:text-blue-300">Instructions</span>
                </div>
                <p className="text-blue-700 dark:text-blue-300 text-sm">{campaignInfo.campaign_instructions}</p>
              </div>
            )}
          </div>

          {/* Join Button */}
          <button
            onClick={handleLink}
            disabled={linkMutation.isPending}
            className="btn btn-primary w-full mt-6 py-4 text-lg flex items-center justify-center gap-3"
          >
            {linkMutation.isPending ? (
              <>
                <div className="w-6 h-6 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Joining Campaign...
              </>
            ) : (
              <>
                <Sparkles size={22} />
                Join Campaign & Start Earning
              </>
            )}
          </button>
        </div>
      )}
    </div>
  )
}
