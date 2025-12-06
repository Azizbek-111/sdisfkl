import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { customerApi } from '../../services/api'
import { ArrowLeft, Video, Plus, ExternalLink, CheckCircle, XCircle, Clock } from 'lucide-react'
import LoadingSpinner from '../../components/LoadingSpinner'

interface Campaign {
  id: string
  title: string
  description?: string
  instructions?: string
  hashtags?: string[]
  platforms: string[]
  views_per_unit: number
  pay_per_unit: number
  min_followers: number
  status: string
  end_date?: string
}

interface Submission {
  id: string
  campaign_id: string
  post_url: string
  platform: string
  views_count: number
  payout_amount: number
  status: string
  elimination_reason?: string
  submitted_at: string
}

export default function AffiliateDetail() {
  const { cafeId } = useParams<{ cafeId: string }>()
  const queryClient = useQueryClient()

  const [showSubmitForm, setShowSubmitForm] = useState(false)
  const [submitData, setSubmitData] = useState({
    campaign_id: '',
    post_url: '',
    platform: 'tiktok' as const,
  })

  const { data, isLoading } = useQuery({
    queryKey: ['affiliate', cafeId],
    queryFn: () => customerApi.getAffiliateDetail(cafeId!),
    enabled: !!cafeId,
  })

  const submitMutation = useMutation({
    mutationFn: () =>
      customerApi.submitVideo(cafeId!, {
        campaign_id: submitData.campaign_id,
        post_url: submitData.post_url,
        platform: submitData.platform,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['affiliate', cafeId] })
      setShowSubmitForm(false)
      setSubmitData({ campaign_id: '', post_url: '', platform: 'tiktok' })
    },
  })

  if (isLoading) return <LoadingSpinner />

  const { cafe, total_earned, campaigns, submissions } = data?.data || {}

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'APPROVED':
        return <CheckCircle className="text-green-500" size={18} />
      case 'ELIMINATED':
        return <XCircle className="text-red-500" size={18} />
      default:
        return <Clock className="text-yellow-500" size={18} />
    }
  }

  return (
    <div>
      <Link to="/customer" className="inline-flex items-center text-primary-600 hover:underline mb-4">
        <ArrowLeft size={20} className="mr-2" />
        Back to Affiliates
      </Link>

      {/* Cafe Info */}
      <div className="card mb-6">
        <div className="flex items-center gap-4 mb-4">
          {cafe?.logo_url ? (
            <img src={cafe.logo_url} alt={cafe.business_name} className="w-16 h-16 rounded-full object-cover" />
          ) : (
            <div className="w-16 h-16 rounded-full bg-primary-100 flex items-center justify-center text-2xl">
              🏪
            </div>
          )}
          <div>
            <h1 className="text-xl font-bold">{cafe?.business_name}</h1>
            {cafe?.description && (
              <p className="text-gray-600 dark:text-gray-400 text-sm">{cafe.description}</p>
            )}
          </div>
        </div>
        <div className="bg-green-50 dark:bg-green-900/20 p-4 rounded-lg">
          <span className="text-sm text-gray-600 dark:text-gray-400">Total Earned</span>
          <p className="text-2xl font-bold text-green-600">${total_earned?.toFixed(2) || '0.00'}</p>
        </div>
      </div>

      {/* Active Campaigns */}
      <div className="mb-6">
        <h2 className="text-lg font-bold mb-3">Active Campaigns</h2>
        {campaigns?.length === 0 ? (
          <p className="text-gray-500">No active campaigns</p>
        ) : (
          <div className="space-y-3">
            {campaigns?.map((campaign: Campaign) => (
              <div key={campaign.id} className="card">
                <h3 className="font-medium mb-2">{campaign.title}</h3>
                {campaign.description && (
                  <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">{campaign.description}</p>
                )}
                <div className="flex flex-wrap gap-2 mb-3">
                  {campaign.platforms.map((p) => (
                    <span key={p} className="px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded text-xs">
                      {p}
                    </span>
                  ))}
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">
                    {campaign.views_per_unit} views = ${campaign.pay_per_unit}
                  </span>
                  {campaign.min_followers > 0 && (
                    <span className="text-gray-500">Min: {campaign.min_followers} followers</span>
                  )}
                </div>
                {campaign.instructions && (
                  <div className="mt-3 p-3 bg-blue-50 dark:bg-blue-900/20 rounded">
                    <p className="text-sm">{campaign.instructions}</p>
                  </div>
                )}
                {campaign.hashtags && campaign.hashtags.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {campaign.hashtags.map((tag) => (
                      <span key={tag} className="text-primary-600 text-sm">
                        #{tag}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Submit Video Button */}
      {campaigns?.length > 0 && (
        <button
          onClick={() => setShowSubmitForm(true)}
          className="btn btn-primary w-full flex items-center justify-center gap-2 mb-6"
        >
          <Plus size={20} />
          Submit Video
        </button>
      )}

      {/* My Submissions */}
      <div>
        <h2 className="text-lg font-bold mb-3">My Submissions</h2>
        {submissions?.length === 0 ? (
          <div className="card text-center py-8">
            <Video size={48} className="mx-auto text-gray-400 mb-3" />
            <p className="text-gray-500">No submissions yet</p>
          </div>
        ) : (
          <div className="space-y-3">
            {submissions?.map((submission: Submission) => (
              <div key={submission.id} className="card">
                <div className="flex items-start justify-between mb-2">
                  <div className="flex items-center gap-2">
                    {getStatusIcon(submission.status)}
                    <span className="font-medium capitalize">{submission.status.toLowerCase()}</span>
                  </div>
                  <span className="text-sm text-gray-500">{submission.platform}</span>
                </div>
                <a
                  href={submission.post_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary-600 hover:underline flex items-center gap-1 text-sm mb-2"
                >
                  View Post <ExternalLink size={14} />
                </a>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">{submission.views_count} views</span>
                  {submission.status === 'APPROVED' && (
                    <span className="text-green-600 font-medium">+${submission.payout_amount}</span>
                  )}
                </div>
                {submission.elimination_reason && (
                  <p className="text-sm text-red-500 mt-2">{submission.elimination_reason}</p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Submit Video Modal */}
      {showSubmitForm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 max-w-md w-full">
            <h3 className="text-lg font-semibold mb-4">Submit Video</h3>

            <div className="mb-4">
              <label className="label">Select Campaign</label>
              <select
                className="input"
                value={submitData.campaign_id}
                onChange={(e) => setSubmitData({ ...submitData, campaign_id: e.target.value })}
              >
                <option value="">Choose a campaign</option>
                {campaigns?.map((c: Campaign) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>
            </div>

            <div className="mb-4">
              <label className="label">Platform</label>
              <select
                className="input"
                value={submitData.platform}
                onChange={(e) =>
                  setSubmitData({ ...submitData, platform: e.target.value as 'tiktok' | 'instagram' })
                }
              >
                <option value="tiktok">TikTok</option>
                <option value="instagram">Instagram</option>
                <option value="youtube">YouTube</option>
              </select>
            </div>

            <div className="mb-4">
              <label className="label">Video URL</label>
              <input
                type="url"
                className="input"
                placeholder="https://..."
                value={submitData.post_url}
                onChange={(e) => setSubmitData({ ...submitData, post_url: e.target.value })}
              />
            </div>

            <div className="flex gap-3">
              <button onClick={() => setShowSubmitForm(false)} className="btn btn-secondary flex-1">
                Cancel
              </button>
              <button
                onClick={() => submitMutation.mutate()}
                disabled={!submitData.campaign_id || !submitData.post_url || submitMutation.isPending}
                className="btn btn-primary flex-1"
              >
                {submitMutation.isPending ? 'Submitting...' : 'Submit'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
