import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { cafeApi } from '../../services/api'
import { ArrowLeft, ExternalLink, CheckCircle, XCircle, Clock, QrCode, Copy, Share2 } from 'lucide-react'
import LoadingSpinner from '../../components/LoadingSpinner'

interface Submission {
  id: string
  customer_id: string
  post_url: string
  platform: string
  views_count: number
  payout_amount: number
  status: string
  elimination_reason?: string
  submitted_at: string
}

interface Campaign {
  id: string
  title: string
  description?: string
  instructions?: string
  hashtags?: string[]
  platforms: string[]
  views_per_unit: number
  pay_per_unit: number
  total_budget: number
  remaining_budget: number
  min_followers: number
  status: string
  qr_code_id: string
}

export default function CampaignDetail() {
  const { campaignId } = useParams<{ campaignId: string }>()
  const queryClient = useQueryClient()

  const [moderatingId, setModeratingId] = useState<string | null>(null)
  const [viewsInput, setViewsInput] = useState('')
  const [eliminateReason, setEliminateReason] = useState('')
  const [copied, setCopied] = useState(false)

  const copyQRCode = (qrCodeId: string) => {
    const scanUrl = `${window.location.origin}/customer/scan/${qrCodeId}`
    navigator.clipboard.writeText(scanUrl)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const shareQRCode = async (campaign: Campaign) => {
    const scanUrl = `${window.location.origin}/customer/scan/${campaign.qr_code_id}`
    if (navigator.share) {
      try {
        await navigator.share({
          title: campaign.title,
          text: `Join my UGC campaign: ${campaign.title}`,
          url: scanUrl,
        })
      } catch (err) {
        copyQRCode(campaign.qr_code_id)
      }
    } else {
      copyQRCode(campaign.qr_code_id)
    }
  }

  const { data: campaigns } = useQuery({
    queryKey: ['cafe-campaigns'],
    queryFn: () => cafeApi.getCampaigns(),
  })

  const { data: submissions, isLoading: submissionsLoading } = useQuery({
    queryKey: ['campaign-submissions', campaignId],
    queryFn: () => cafeApi.getCampaignSubmissions(campaignId!),
    enabled: !!campaignId,
  })

  const approveMutation = useMutation({
    mutationFn: ({ submissionId, viewsCount }: { submissionId: string; viewsCount: number }) =>
      cafeApi.approveSubmission(campaignId!, submissionId, viewsCount),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['campaign-submissions', campaignId] })
      queryClient.invalidateQueries({ queryKey: ['cafe-campaigns'] })
      setModeratingId(null)
      setViewsInput('')
    },
  })

  const eliminateMutation = useMutation({
    mutationFn: ({ submissionId, reason }: { submissionId: string; reason: string }) =>
      cafeApi.eliminateSubmission(campaignId!, submissionId, reason),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['campaign-submissions', campaignId] })
      setModeratingId(null)
      setEliminateReason('')
    },
  })

  const campaign = campaigns?.data?.find((c: Campaign) => c.id === campaignId)

  if (!campaign) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500">Campaign not found</p>
        <Link to="/cafe/campaigns" className="text-primary-600 hover:underline">
          Back to campaigns
        </Link>
      </div>
    )
  }

  const pendingSubmissions = submissions?.data?.filter((s: Submission) => s.status === 'PENDING') || []
  const reviewedSubmissions = submissions?.data?.filter((s: Submission) => s.status !== 'PENDING') || []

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
      <Link to="/cafe/campaigns" className="inline-flex items-center text-primary-600 hover:underline mb-4">
        <ArrowLeft size={20} className="mr-2" />
        Back to Campaigns
      </Link>

      {/* Campaign Info */}
      <div className="card mb-6">
        <h1 className="text-xl font-bold mb-2">{campaign.title}</h1>
        {campaign.description && (
          <p className="text-gray-600 dark:text-gray-400 mb-4">{campaign.description}</p>
        )}

        <div className="grid grid-cols-2 gap-4 mb-4">
          <div className="bg-gray-50 dark:bg-gray-700/50 p-3 rounded-lg">
            <p className="text-sm text-gray-500">Budget</p>
            <p className="font-bold">
              ${campaign.remaining_budget.toFixed(2)} / ${campaign.total_budget.toFixed(2)}
            </p>
          </div>
          <div className="bg-gray-50 dark:bg-gray-700/50 p-3 rounded-lg">
            <p className="text-sm text-gray-500">Pay Rate</p>
            <p className="font-bold">
              {campaign.views_per_unit} views = ${campaign.pay_per_unit}
            </p>
          </div>
        </div>

        {campaign.instructions && (
          <div className="bg-blue-50 dark:bg-blue-900/20 p-3 rounded-lg mb-4">
            <p className="text-sm font-medium mb-1">Instructions</p>
            <p className="text-sm">{campaign.instructions}</p>
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          {campaign.platforms.map((p: string) => (
            <span key={p} className="px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded text-sm">
              {p}
            </span>
          ))}
          <span
            className={`px-2 py-1 rounded text-sm ${
              campaign.status === 'ACTIVE'
                ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400'
                : 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400'
            }`}
          >
            {campaign.status}
          </span>
        </div>
      </div>

      {/* Campaign QR Code */}
      <div className="card mb-6">
        <div className="flex items-center gap-2 mb-3">
          <QrCode size={20} className="text-primary-600" />
          <h2 className="font-bold">Campaign QR Code</h2>
        </div>
        <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
          Share this unique QR code or link to let customers join this campaign
        </p>

        {/* QR Code Display */}
        <div className="bg-white dark:bg-gray-800 border-2 border-dashed border-gray-300 dark:border-gray-600 rounded-lg p-6 text-center mb-4">
          <div className="inline-block p-4 bg-gray-100 dark:bg-gray-700 rounded-lg mb-3">
            <QrCode size={120} className="text-gray-800 dark:text-gray-200" />
          </div>
          <p className="text-sm font-mono text-gray-600 dark:text-gray-400 break-all">
            {campaign.qr_code_id}
          </p>
        </div>

        {/* Share Buttons */}
        <div className="flex gap-2">
          <button
            onClick={() => copyQRCode(campaign.qr_code_id)}
            className="btn btn-secondary flex-1 flex items-center justify-center gap-2"
          >
            <Copy size={16} />
            {copied ? 'Copied!' : 'Copy Link'}
          </button>
          <button
            onClick={() => shareQRCode(campaign)}
            className="btn btn-primary flex-1 flex items-center justify-center gap-2"
          >
            <Share2 size={16} />
            Share
          </button>
        </div>

        <p className="text-xs text-gray-500 mt-3 text-center">
          Customers can scan this QR or visit the link to become affiliates for this campaign
        </p>
      </div>

      {/* Pending Submissions */}
      {pendingSubmissions.length > 0 && (
        <div className="mb-6">
          <h2 className="font-bold text-yellow-600 mb-3">Pending Review ({pendingSubmissions.length})</h2>
          <div className="space-y-3">
            {pendingSubmissions.map((submission: Submission) => (
              <div key={submission.id} className="card border-l-4 border-yellow-500">
                <div className="flex justify-between items-start mb-3">
                  <div>
                    <span className="text-sm text-gray-500 capitalize">{submission.platform}</span>
                    <a
                      href={submission.post_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1 text-primary-600 hover:underline"
                    >
                      View Video <ExternalLink size={14} />
                    </a>
                  </div>
                  <span className="text-sm text-gray-500">
                    {new Date(submission.submitted_at).toLocaleDateString()}
                  </span>
                </div>

                {moderatingId === submission.id ? (
                  <div className="space-y-3">
                    <div>
                      <label className="label">Views Count</label>
                      <input
                        type="number"
                        className="input"
                        min={0}
                        value={viewsInput}
                        onChange={(e) => setViewsInput(e.target.value)}
                        placeholder="Enter view count"
                      />
                      <p className="text-sm text-gray-500 mt-1">
                        Payout: $
                        {(
                          Math.floor(parseInt(viewsInput || '0') / campaign.views_per_unit) *
                          campaign.pay_per_unit
                        ).toFixed(2)}
                      </p>
                    </div>

                    <div className="flex gap-2">
                      <button
                        onClick={() =>
                          approveMutation.mutate({
                            submissionId: submission.id,
                            viewsCount: parseInt(viewsInput),
                          })
                        }
                        disabled={!viewsInput || approveMutation.isPending}
                        className="btn btn-primary flex-1"
                      >
                        {approveMutation.isPending ? 'Approving...' : 'Approve'}
                      </button>
                      <button onClick={() => setModeratingId(null)} className="btn btn-secondary">
                        Cancel
                      </button>
                    </div>

                    <div className="border-t pt-3">
                      <label className="label">Or eliminate with reason</label>
                      <input
                        type="text"
                        className="input mb-2"
                        value={eliminateReason}
                        onChange={(e) => setEliminateReason(e.target.value)}
                        placeholder="Reason for elimination"
                      />
                      <button
                        onClick={() =>
                          eliminateMutation.mutate({
                            submissionId: submission.id,
                            reason: eliminateReason,
                          })
                        }
                        disabled={!eliminateReason || eliminateMutation.isPending}
                        className="btn btn-danger w-full"
                      >
                        {eliminateMutation.isPending ? 'Eliminating...' : 'Eliminate'}
                      </button>
                    </div>
                  </div>
                ) : (
                  <button
                    onClick={() => setModeratingId(submission.id)}
                    className="btn btn-primary w-full"
                  >
                    Review
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Reviewed Submissions */}
      <div>
        <h2 className="font-bold mb-3">Reviewed ({reviewedSubmissions.length})</h2>
        {submissionsLoading ? (
          <LoadingSpinner />
        ) : reviewedSubmissions.length === 0 ? (
          <p className="text-gray-500 text-center py-8">No reviewed submissions yet</p>
        ) : (
          <div className="space-y-3">
            {reviewedSubmissions.map((submission: Submission) => (
              <div key={submission.id} className="card">
                <div className="flex justify-between items-start">
                  <div className="flex items-center gap-2">
                    {getStatusIcon(submission.status)}
                    <span className="font-medium capitalize">{submission.status.toLowerCase()}</span>
                  </div>
                  <span className="text-sm text-gray-500 capitalize">{submission.platform}</span>
                </div>

                <a
                  href={submission.post_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1 text-primary-600 hover:underline text-sm my-2"
                >
                  View Video <ExternalLink size={14} />
                </a>

                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">{submission.views_count} views</span>
                  {submission.status === 'APPROVED' && (
                    <span className="text-green-600 font-medium">-${submission.payout_amount}</span>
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
    </div>
  )
}
