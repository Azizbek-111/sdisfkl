import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { cafeApi } from '../../services/api'
import { useAuth } from '../../contexts/AuthContext'
import {
  QrCode, Copy, Check, User, Phone, Store, MapPin, Globe,
  Instagram, Music2, Image, Link2, Building2, Sparkles, X, Edit3, Save
} from 'lucide-react'
import LoadingSpinner from '../../components/LoadingSpinner'

interface CafeProfile {
  id: string
  business_name: string
  description?: string
  address?: string
  city?: string
  country?: string
  logo_url?: string
  cover_image_url?: string
  website_url?: string
  instagram_handle?: string
  tiktok_handle?: string
  qr_code_id: string
}

export default function CafeAccount() {
  const { user } = useAuth()
  const queryClient = useQueryClient()

  const [editing, setEditing] = useState(false)
  const [copied, setCopied] = useState(false)
  const [formData, setFormData] = useState<Partial<CafeProfile>>({})

  const { data: profile, isLoading } = useQuery({
    queryKey: ['cafe-profile'],
    queryFn: () => cafeApi.getProfile(),
  })

  const updateMutation = useMutation({
    mutationFn: (data: Partial<CafeProfile>) => cafeApi.updateProfile(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cafe-profile'] })
      setEditing(false)
    },
  })

  const handleEdit = () => {
    setFormData(profile?.data || {})
    setEditing(true)
  }

  const handleCopyQR = () => {
    const qrUrl = `${window.location.origin}/qr/${profile?.data?.qr_code_id}`
    navigator.clipboard.writeText(qrUrl)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  if (isLoading) return <LoadingSpinner text="Loading your account" />

  const cafeProfile = profile?.data as CafeProfile

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="animate-fade-in-down">
        <h1 className="text-2xl font-bold mb-1">
          Business Account <span className="animate-float inline-block">🏪</span>
        </h1>
        <p className="text-gray-500 dark:text-gray-400">
          Manage your profile and QR code
        </p>
      </div>

      {/* Owner Card */}
      <div className="card relative overflow-hidden animate-fade-in-up">
        <div className="absolute -top-10 -right-10 w-32 h-32 bg-gradient-to-br from-indigo-500/20 to-purple-500/20 rounded-full blur-2xl" />

        <div className="relative flex items-center gap-4">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30">
            <User size={28} className="text-white" />
          </div>
          <div className="flex-1">
            <p className="text-sm text-gray-500 dark:text-gray-400">Account Owner</p>
            <h2 className="text-xl font-bold">{user?.full_name}</h2>
            <div className="flex items-center gap-1 mt-1 text-gray-500 dark:text-gray-400 text-sm">
              <Phone size={14} />
              {user?.phone_number}
            </div>
          </div>
        </div>
      </div>

      {/* QR Code Card */}
      <div className="card relative overflow-hidden animate-fade-in-up" style={{ animationDelay: '50ms' }}>
        <div className="absolute inset-0 bg-gradient-to-br from-indigo-500/5 via-purple-500/5 to-pink-500/5" />

        <div className="relative">
          <div className="flex items-center gap-4 mb-6">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30 animate-pulse-glow">
              <QrCode size={28} className="text-white" />
            </div>
            <div>
              <h3 className="font-bold text-lg">Your QR Code</h3>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                Share with customers to let them join campaigns
              </p>
            </div>
          </div>

          {/* QR URL Display */}
          <div className="p-4 rounded-xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 mb-4">
            <p className="text-sm text-gray-500 dark:text-gray-400 mb-2">Campaign Link</p>
            <div className="flex items-center gap-3">
              <div className="flex-1 p-3 rounded-lg bg-gray-50 dark:bg-gray-800 border border-gray-100 dark:border-gray-700">
                <p className="font-mono text-sm break-all text-indigo-600 dark:text-indigo-400">
                  {window.location.origin}/qr/{cafeProfile?.qr_code_id}
                </p>
              </div>
            </div>
          </div>

          {/* Copy Button */}
          <button
            onClick={handleCopyQR}
            className={`w-full py-4 rounded-xl font-semibold flex items-center justify-center gap-3 transition-all ${
              copied
                ? 'bg-emerald-500 text-white'
                : 'bg-gradient-to-r from-indigo-500 to-purple-500 text-white hover:shadow-lg hover:shadow-indigo-500/30 hover:-translate-y-0.5'
            }`}
          >
            {copied ? (
              <>
                <Check size={22} className="animate-scale-in" />
                Copied to Clipboard!
              </>
            ) : (
              <>
                <Copy size={22} />
                Copy QR Link
                <Sparkles size={18} className="animate-pulse" />
              </>
            )}
          </button>

          {/* Tip */}
          <p className="text-center text-gray-500 text-sm mt-4">
            Tip: Print this QR code and display it at your business!
          </p>
        </div>
      </div>

      {/* Business Profile Card */}
      <div className="card animate-fade-in-up" style={{ animationDelay: '100ms' }}>
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center">
              <Store size={20} className="text-white" />
            </div>
            <h3 className="text-lg font-bold">Business Profile</h3>
          </div>
          {!editing && (
            <button
              onClick={handleEdit}
              className="btn btn-secondary flex items-center gap-2"
            >
              <Edit3 size={16} />
              Edit
            </button>
          )}
        </div>

        {editing ? (
          <div className="space-y-4 animate-fade-in">
            <div>
              <label className="label">Business Name</label>
              <div className="relative">
                <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                  <Building2 size={18} />
                </div>
                <input
                  type="text"
                  className="input pl-12"
                  value={formData.business_name || ''}
                  onChange={(e) => setFormData({ ...formData, business_name: e.target.value })}
                />
              </div>
            </div>

            <div>
              <label className="label">Description</label>
              <textarea
                className="input min-h-[100px]"
                placeholder="Tell customers about your business..."
                value={formData.description || ''}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              />
            </div>

            <div>
              <label className="label">Address</label>
              <div className="relative">
                <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                  <MapPin size={18} />
                </div>
                <input
                  type="text"
                  className="input pl-12"
                  placeholder="123 Main Street"
                  value={formData.address || ''}
                  onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">City</label>
                <input
                  type="text"
                  className="input"
                  placeholder="New York"
                  value={formData.city || ''}
                  onChange={(e) => setFormData({ ...formData, city: e.target.value })}
                />
              </div>
              <div>
                <label className="label">Country</label>
                <input
                  type="text"
                  className="input"
                  placeholder="USA"
                  value={formData.country || ''}
                  onChange={(e) => setFormData({ ...formData, country: e.target.value })}
                />
              </div>
            </div>

            <div>
              <label className="label">Logo URL</label>
              <div className="relative">
                <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                  <Image size={18} />
                </div>
                <input
                  type="url"
                  className="input pl-12"
                  placeholder="https://..."
                  value={formData.logo_url || ''}
                  onChange={(e) => setFormData({ ...formData, logo_url: e.target.value })}
                />
              </div>
            </div>

            <div>
              <label className="label">Website</label>
              <div className="relative">
                <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                  <Globe size={18} />
                </div>
                <input
                  type="url"
                  className="input pl-12"
                  placeholder="https://yourbusiness.com"
                  value={formData.website_url || ''}
                  onChange={(e) => setFormData({ ...formData, website_url: e.target.value })}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Instagram</label>
                <div className="relative">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                    <Instagram size={18} />
                  </div>
                  <input
                    type="text"
                    className="input pl-12"
                    placeholder="@handle"
                    value={formData.instagram_handle || ''}
                    onChange={(e) => setFormData({ ...formData, instagram_handle: e.target.value })}
                  />
                </div>
              </div>
              <div>
                <label className="label">TikTok</label>
                <div className="relative">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                    <Music2 size={18} />
                  </div>
                  <input
                    type="text"
                    className="input pl-12"
                    placeholder="@handle"
                    value={formData.tiktok_handle || ''}
                    onChange={(e) => setFormData({ ...formData, tiktok_handle: e.target.value })}
                  />
                </div>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3 pt-4">
              <button
                onClick={() => setEditing(false)}
                className="btn btn-secondary flex-1 flex items-center justify-center gap-2"
              >
                <X size={18} />
                Cancel
              </button>
              <button
                onClick={() => updateMutation.mutate(formData)}
                disabled={updateMutation.isPending}
                className="btn btn-primary flex-1 flex items-center justify-center gap-2"
              >
                {updateMutation.isPending ? (
                  <>
                    <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    Saving...
                  </>
                ) : (
                  <>
                    <Save size={18} />
                    Save Changes
                  </>
                )}
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Business Name */}
            <div className="flex items-start gap-4 p-4 rounded-xl bg-gray-50 dark:bg-gray-700/50">
              <div className="w-10 h-10 rounded-lg bg-indigo-100 dark:bg-indigo-900/30 flex items-center justify-center">
                <Building2 size={18} className="text-indigo-600 dark:text-indigo-400" />
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Business Name</p>
                <p className="font-semibold text-lg">{cafeProfile?.business_name}</p>
              </div>
            </div>

            {/* Description */}
            {cafeProfile?.description && (
              <div className="p-4 rounded-xl bg-gray-50 dark:bg-gray-700/50">
                <p className="text-sm text-gray-500 dark:text-gray-400 mb-1">About</p>
                <p className="text-gray-700 dark:text-gray-300">{cafeProfile.description}</p>
              </div>
            )}

            {/* Location */}
            {(cafeProfile?.address || cafeProfile?.city || cafeProfile?.country) && (
              <div className="flex items-start gap-4 p-4 rounded-xl bg-gray-50 dark:bg-gray-700/50">
                <div className="w-10 h-10 rounded-lg bg-emerald-100 dark:bg-emerald-900/30 flex items-center justify-center">
                  <MapPin size={18} className="text-emerald-600 dark:text-emerald-400" />
                </div>
                <div>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Location</p>
                  {cafeProfile?.address && <p className="font-medium">{cafeProfile.address}</p>}
                  <p className="text-gray-600 dark:text-gray-400">
                    {[cafeProfile.city, cafeProfile.country].filter(Boolean).join(', ')}
                  </p>
                </div>
              </div>
            )}

            {/* Website */}
            {cafeProfile?.website_url && (
              <div className="flex items-center gap-4 p-4 rounded-xl bg-gray-50 dark:bg-gray-700/50">
                <div className="w-10 h-10 rounded-lg bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center">
                  <Link2 size={18} className="text-blue-600 dark:text-blue-400" />
                </div>
                <div className="flex-1">
                  <p className="text-sm text-gray-500 dark:text-gray-400">Website</p>
                  <a
                    href={cafeProfile.website_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-medium text-indigo-600 dark:text-indigo-400 hover:underline"
                  >
                    {cafeProfile.website_url}
                  </a>
                </div>
              </div>
            )}

            {/* Social Media */}
            {(cafeProfile?.instagram_handle || cafeProfile?.tiktok_handle) && (
              <div className="grid grid-cols-2 gap-4">
                {cafeProfile.instagram_handle && (
                  <div className="flex items-center gap-3 p-4 rounded-xl bg-gradient-to-br from-pink-50 to-purple-50 dark:from-pink-900/20 dark:to-purple-900/20 border border-pink-100 dark:border-pink-800/30">
                    <Instagram size={20} className="text-pink-600 dark:text-pink-400" />
                    <span className="font-medium text-pink-700 dark:text-pink-300">{cafeProfile.instagram_handle}</span>
                  </div>
                )}
                {cafeProfile.tiktok_handle && (
                  <div className="flex items-center gap-3 p-4 rounded-xl bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-800 dark:to-gray-700 border border-gray-200 dark:border-gray-600">
                    <Music2 size={20} className="text-gray-700 dark:text-gray-300" />
                    <span className="font-medium">{cafeProfile.tiktok_handle}</span>
                  </div>
                )}
              </div>
            )}

            {/* Empty State for incomplete profile */}
            {!cafeProfile?.description && !cafeProfile?.address && !cafeProfile?.website_url && (
              <div className="p-6 rounded-xl bg-gradient-to-r from-amber-50 to-orange-50 dark:from-amber-900/20 dark:to-orange-900/20 border border-amber-200 dark:border-amber-800/50 text-center">
                <p className="text-amber-800 dark:text-amber-200 font-medium mb-2">
                  Complete your profile!
                </p>
                <p className="text-amber-700 dark:text-amber-300 text-sm mb-4">
                  A complete profile helps creators know more about your business
                </p>
                <button onClick={handleEdit} className="btn btn-primary">
                  <Edit3 size={16} className="mr-2" />
                  Add Details
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
