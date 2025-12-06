import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { cafeApi } from '../../services/api'
import {
  Plus, ChevronRight, Pause, Play, Megaphone, DollarSign, Eye, Users,
  Hash, FileText, Target, Sparkles, X, Check, AlertCircle, Zap, TrendingUp
} from 'lucide-react'
import LoadingSpinner from '../../components/LoadingSpinner'

interface Campaign {
  id: string
  title: string
  description?: string
  status: string
  total_budget: number
  remaining_budget: number
  views_per_unit: number
  pay_per_unit: number
  min_followers: number
  submissions_count: number
  pending_submissions_count: number
  qr_code_id?: string
}

export default function CafeCampaigns() {
  const queryClient = useQueryClient()
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [createStep, setCreateStep] = useState(1)
  const [error, setError] = useState('')
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    instructions: '',
    hashtags: '',
    platforms: ['tiktok', 'instagram'],
    views_per_unit: 1000,
    pay_per_unit: 10,
    total_budget: 100,
    min_followers: 0,
  })

  const { data: campaigns, isLoading } = useQuery({
    queryKey: ['cafe-campaigns'],
    queryFn: () => cafeApi.getCampaigns(),
  })

  const createMutation = useMutation({
    mutationFn: () =>
      cafeApi.createCampaign({
        title: formData.title,
        description: formData.description || undefined,
        instructions: formData.instructions || undefined,
        hashtags: formData.hashtags ? formData.hashtags.split(',').map((t) => t.trim()).filter(Boolean) : undefined,
        platforms: formData.platforms,
        views_per_unit: formData.views_per_unit,
        pay_per_unit: formData.pay_per_unit,
        total_budget: formData.total_budget,
        min_followers: formData.min_followers,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cafe-campaigns'] })
      setShowCreateForm(false)
      setCreateStep(1)
      setError('')
      setFormData({
        title: '',
        description: '',
        instructions: '',
        hashtags: '',
        platforms: ['tiktok', 'instagram'],
        views_per_unit: 1000,
        pay_per_unit: 10,
        total_budget: 100,
        min_followers: 0,
      })
    },
    onError: (err: { response?: { data?: { detail?: string } } }) => {
      setError(err.response?.data?.detail || 'Failed to create campaign. Please try again.')
    },
  })

  const toggleStatusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      cafeApi.updateCampaign(id, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cafe-campaigns'] })
    },
  })

  if (isLoading) return <LoadingSpinner text="Loading campaigns" />

  const activeCampaigns = campaigns?.data?.filter((c: Campaign) => c.status === 'ACTIVE') || []
  const pausedCampaigns = campaigns?.data?.filter((c: Campaign) => c.status === 'PAUSED') || []
  const otherCampaigns = campaigns?.data?.filter((c: Campaign) => !['ACTIVE', 'PAUSED'].includes(c.status)) || []

  const budgetSpent = formData.total_budget - (formData.total_budget || 0)
  const estimatedCreators = Math.floor(formData.total_budget / formData.pay_per_unit)

  const CampaignCard = ({ campaign, index }: { campaign: Campaign; index: number }) => {
    const budgetPercent = ((campaign.total_budget - campaign.remaining_budget) / campaign.total_budget) * 100

    return (
      <Link
        to={`/cafe/campaigns/${campaign.id}`}
        className="card-interactive group animate-fade-in-up"
        style={{ animationDelay: `${index * 75}ms` }}
      >
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-4">
            <div className={`w-14 h-14 rounded-2xl flex items-center justify-center shadow-lg transition-transform group-hover:scale-110 ${
              campaign.status === 'ACTIVE'
                ? 'bg-gradient-to-br from-emerald-500 to-teal-600 shadow-emerald-500/30'
                : campaign.status === 'PAUSED'
                ? 'bg-gradient-to-br from-amber-500 to-orange-600 shadow-amber-500/30'
                : 'bg-gradient-to-br from-gray-400 to-gray-500 shadow-gray-500/30'
            }`}>
              <Megaphone size={24} className="text-white" />
            </div>
            <div>
              <h3 className="font-bold text-lg text-gray-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors">
                {campaign.title}
              </h3>
              <div className="flex items-center gap-2 mt-1">
                <span className={`badge ${
                  campaign.status === 'ACTIVE' ? 'badge-success' :
                  campaign.status === 'PAUSED' ? 'badge-warning' : 'badge-info'
                }`}>
                  {campaign.status}
                </span>
                {campaign.pending_submissions_count > 0 && (
                  <span className="badge badge-warning animate-pulse">
                    {campaign.pending_submissions_count} pending
                  </span>
                )}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {campaign.status === 'ACTIVE' && (
              <button
                onClick={(e) => {
                  e.preventDefault()
                  toggleStatusMutation.mutate({ id: campaign.id, status: 'PAUSED' })
                }}
                className="icon-btn hover:bg-amber-100 dark:hover:bg-amber-900/30"
                title="Pause campaign"
              >
                <Pause size={18} className="text-amber-600" />
              </button>
            )}
            {campaign.status === 'PAUSED' && (
              <button
                onClick={(e) => {
                  e.preventDefault()
                  toggleStatusMutation.mutate({ id: campaign.id, status: 'ACTIVE' })
                }}
                className="icon-btn hover:bg-emerald-100 dark:hover:bg-emerald-900/30"
                title="Resume campaign"
              >
                <Play size={18} className="text-emerald-600" />
              </button>
            )}
            <div className="w-8 h-8 rounded-full bg-gray-100 dark:bg-gray-700 flex items-center justify-center group-hover:bg-indigo-100 dark:group-hover:bg-indigo-900/30 transition-colors">
              <ChevronRight size={18} className="text-gray-400 group-hover:text-indigo-600" />
            </div>
          </div>
        </div>

        {campaign.description && (
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-4 line-clamp-2">
            {campaign.description}
          </p>
        )}

        {/* Budget Progress Bar */}
        <div className="mb-4">
          <div className="flex justify-between text-sm mb-2">
            <span className="text-gray-500">Budget Used</span>
            <span className="font-semibold text-gray-900 dark:text-white">
              ${(campaign.total_budget - campaign.remaining_budget).toFixed(0)} / ${campaign.total_budget.toFixed(0)}
            </span>
          </div>
          <div className="h-2 bg-gray-100 dark:bg-gray-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full transition-all duration-500"
              style={{ width: `${budgetPercent}%` }}
            />
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-3 gap-4">
          <div className="text-center p-3 rounded-xl bg-gray-50 dark:bg-gray-700/50">
            <div className="flex items-center justify-center gap-1 text-indigo-600 dark:text-indigo-400 mb-1">
              <Eye size={14} />
              <span className="text-sm font-medium">{campaign.views_per_unit}</span>
            </div>
            <span className="text-xs text-gray-500">views/unit</span>
          </div>
          <div className="text-center p-3 rounded-xl bg-gray-50 dark:bg-gray-700/50">
            <div className="flex items-center justify-center gap-1 text-emerald-600 dark:text-emerald-400 mb-1">
              <DollarSign size={14} />
              <span className="text-sm font-medium">{campaign.pay_per_unit}</span>
            </div>
            <span className="text-xs text-gray-500">per unit</span>
          </div>
          <div className="text-center p-3 rounded-xl bg-gray-50 dark:bg-gray-700/50">
            <div className="flex items-center justify-center gap-1 text-purple-600 dark:text-purple-400 mb-1">
              <Users size={14} />
              <span className="text-sm font-medium">{campaign.submissions_count}</span>
            </div>
            <span className="text-xs text-gray-500">submissions</span>
          </div>
        </div>
      </Link>
    )
  }

  const resetForm = () => {
    setShowCreateForm(false)
    setCreateStep(1)
    setError('')
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center animate-fade-in-down">
        <div>
          <h1 className="text-2xl font-bold mb-1">Campaigns</h1>
          <p className="text-gray-500 dark:text-gray-400">
            Manage your UGC campaigns
          </p>
        </div>
        <button
          onClick={() => setShowCreateForm(true)}
          className="btn btn-primary flex items-center gap-2 group"
        >
          <Plus size={20} className="group-hover:rotate-90 transition-transform" />
          <span>Create</span>
        </button>
      </div>

      {/* Stats Overview */}
      {campaigns?.data?.length > 0 && (
        <div className="grid grid-cols-3 gap-4 animate-fade-in-up">
          <div className="stat-card">
            <div className="flex items-center gap-2 mb-2">
              <div className="w-8 h-8 rounded-lg bg-emerald-100 dark:bg-emerald-900/30 flex items-center justify-center">
                <Zap size={16} className="text-emerald-600" />
              </div>
              <span className="text-2xl font-bold">{activeCampaigns.length}</span>
            </div>
            <span className="text-sm text-gray-500">Active</span>
          </div>
          <div className="stat-card">
            <div className="flex items-center gap-2 mb-2">
              <div className="w-8 h-8 rounded-lg bg-amber-100 dark:bg-amber-900/30 flex items-center justify-center">
                <Pause size={16} className="text-amber-600" />
              </div>
              <span className="text-2xl font-bold">{pausedCampaigns.length}</span>
            </div>
            <span className="text-sm text-gray-500">Paused</span>
          </div>
          <div className="stat-card">
            <div className="flex items-center gap-2 mb-2">
              <div className="w-8 h-8 rounded-lg bg-indigo-100 dark:bg-indigo-900/30 flex items-center justify-center">
                <TrendingUp size={16} className="text-indigo-600" />
              </div>
              <span className="text-2xl font-bold">{campaigns?.data?.length || 0}</span>
            </div>
            <span className="text-sm text-gray-500">Total</span>
          </div>
        </div>
      )}

      {/* Active Campaigns */}
      {activeCampaigns.length > 0 && (
        <div className="animate-fade-in-up" style={{ animationDelay: '100ms' }}>
          <div className="flex items-center gap-2 mb-4">
            <div className="w-3 h-3 rounded-full bg-emerald-500 animate-pulse" />
            <h2 className="font-bold text-lg">Active Campaigns</h2>
          </div>
          <div className="space-y-4">
            {activeCampaigns.map((c: Campaign, i: number) => (
              <CampaignCard key={c.id} campaign={c} index={i} />
            ))}
          </div>
        </div>
      )}

      {/* Paused Campaigns */}
      {pausedCampaigns.length > 0 && (
        <div className="animate-fade-in-up" style={{ animationDelay: '200ms' }}>
          <div className="flex items-center gap-2 mb-4">
            <div className="w-3 h-3 rounded-full bg-amber-500" />
            <h2 className="font-bold text-lg">Paused Campaigns</h2>
          </div>
          <div className="space-y-4">
            {pausedCampaigns.map((c: Campaign, i: number) => (
              <CampaignCard key={c.id} campaign={c} index={i} />
            ))}
          </div>
        </div>
      )}

      {/* Other Campaigns */}
      {otherCampaigns.length > 0 && (
        <div className="animate-fade-in-up" style={{ animationDelay: '300ms' }}>
          <div className="flex items-center gap-2 mb-4">
            <div className="w-3 h-3 rounded-full bg-gray-400" />
            <h2 className="font-bold text-lg">Completed / Cancelled</h2>
          </div>
          <div className="space-y-4">
            {otherCampaigns.map((c: Campaign, i: number) => (
              <CampaignCard key={c.id} campaign={c} index={i} />
            ))}
          </div>
        </div>
      )}

      {/* Empty State */}
      {campaigns?.data?.length === 0 && (
        <div className="card empty-state animate-scale-in">
          <div className="empty-state-icon animate-float">
            <Megaphone size={40} />
          </div>
          <h3 className="text-xl font-bold mb-2">No campaigns yet</h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6 max-w-sm">
            Create your first campaign to start connecting with content creators and grow your brand!
          </p>
          <button onClick={() => setShowCreateForm(true)} className="btn btn-primary">
            <Sparkles size={18} className="mr-2" />
            Create Your First Campaign
          </button>
        </div>
      )}

      {/* Create Campaign Modal - Multi-Step Wizard */}
      {showCreateForm && (
        <div
          className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4 animate-fade-in"
          onClick={resetForm}
        >
          <div
            className="bg-white dark:bg-gray-800 rounded-3xl w-full max-w-2xl max-h-[90vh] overflow-hidden shadow-2xl animate-scale-in border border-gray-100 dark:border-gray-700"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header with Steps */}
            <div className="bg-gradient-to-r from-indigo-500 to-purple-600 p-6 text-white">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-bold">Create New Campaign</h2>
                <button onClick={resetForm} className="p-2 hover:bg-white/20 rounded-full transition-colors">
                  <X size={20} />
                </button>
              </div>

              {/* Step Indicators */}
              <div className="flex items-center gap-2">
                {[1, 2, 3].map((step) => (
                  <div key={step} className="flex-1 flex items-center">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-sm transition-all ${
                      createStep >= step
                        ? 'bg-white text-indigo-600'
                        : 'bg-white/30 text-white/70'
                    }`}>
                      {createStep > step ? <Check size={16} /> : step}
                    </div>
                    {step < 3 && (
                      <div className={`flex-1 h-1 mx-2 rounded-full transition-all ${
                        createStep > step ? 'bg-white' : 'bg-white/30'
                      }`} />
                    )}
                  </div>
                ))}
              </div>
              <div className="flex justify-between mt-2 text-sm text-white/80">
                <span>Basics</span>
                <span>Pricing</span>
                <span>Details</span>
              </div>
            </div>

            {/* Form Content */}
            <div className="p-6 overflow-y-auto max-h-[50vh]">
              {error && (
                <div className="mb-4 p-4 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 flex items-center gap-3 animate-fade-in">
                  <AlertCircle className="text-red-500 flex-shrink-0" size={20} />
                  <p className="text-red-600 dark:text-red-400 text-sm">{error}</p>
                </div>
              )}

              {/* Step 1: Basics */}
              {createStep === 1 && (
                <div className="space-y-6 animate-fade-in-up">
                  <div>
                    <label className="label flex items-center gap-2">
                      <Target size={16} className="text-indigo-500" />
                      Campaign Title *
                    </label>
                    <input
                      type="text"
                      className="input"
                      placeholder="e.g., Summer Promo 2024"
                      value={formData.title}
                      onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    />
                  </div>

                  <div>
                    <label className="label flex items-center gap-2">
                      <FileText size={16} className="text-indigo-500" />
                      Description
                    </label>
                    <textarea
                      className="input"
                      rows={3}
                      placeholder="What is this campaign about?"
                      value={formData.description}
                      onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    />
                  </div>

                  <div>
                    <label className="label flex items-center gap-2">
                      <Hash size={16} className="text-indigo-500" />
                      Hashtags
                    </label>
                    <input
                      type="text"
                      className="input"
                      placeholder="mycafe, foodie, summer (comma-separated)"
                      value={formData.hashtags}
                      onChange={(e) => setFormData({ ...formData, hashtags: e.target.value })}
                    />
                    {formData.hashtags && (
                      <div className="flex flex-wrap gap-2 mt-2">
                        {formData.hashtags.split(',').filter(Boolean).map((tag, i) => (
                          <span key={i} className="px-3 py-1 bg-indigo-100 dark:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400 rounded-full text-sm">
                            #{tag.trim()}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Step 2: Pricing */}
              {createStep === 2 && (
                <div className="space-y-6 animate-fade-in-up">
                  <div className="card-gradient p-6 mb-6">
                    <div className="text-center">
                      <p className="text-white/80 text-sm mb-1">Estimated Reach</p>
                      <p className="text-4xl font-bold">{estimatedCreators}</p>
                      <p className="text-white/80 text-sm">creators can participate</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="label flex items-center gap-2">
                        <DollarSign size={16} className="text-emerald-500" />
                        Total Budget *
                      </label>
                      <div className="relative">
                        <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">$</span>
                        <input
                          type="number"
                          className="input pl-8"
                          min={10}
                          value={formData.total_budget}
                          onChange={(e) => setFormData({ ...formData, total_budget: parseFloat(e.target.value) || 0 })}
                        />
                      </div>
                    </div>
                    <div>
                      <label className="label flex items-center gap-2">
                        <DollarSign size={16} className="text-emerald-500" />
                        Pay Per Unit *
                      </label>
                      <div className="relative">
                        <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">$</span>
                        <input
                          type="number"
                          className="input pl-8"
                          min={1}
                          step={0.5}
                          value={formData.pay_per_unit}
                          onChange={(e) => setFormData({ ...formData, pay_per_unit: parseFloat(e.target.value) || 0 })}
                        />
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="label flex items-center gap-2">
                        <Eye size={16} className="text-indigo-500" />
                        Views Per Unit *
                      </label>
                      <input
                        type="number"
                        className="input"
                        min={100}
                        step={100}
                        value={formData.views_per_unit}
                        onChange={(e) => setFormData({ ...formData, views_per_unit: parseInt(e.target.value) || 0 })}
                      />
                    </div>
                    <div>
                      <label className="label flex items-center gap-2">
                        <Users size={16} className="text-purple-500" />
                        Min Followers
                      </label>
                      <input
                        type="number"
                        className="input"
                        min={0}
                        value={formData.min_followers}
                        onChange={(e) => setFormData({ ...formData, min_followers: parseInt(e.target.value) || 0 })}
                      />
                    </div>
                  </div>

                  <div className="p-4 bg-indigo-50 dark:bg-indigo-900/20 rounded-xl">
                    <p className="text-sm text-indigo-700 dark:text-indigo-300">
                      <strong>How it works:</strong> Creators earn ${formData.pay_per_unit} for every {formData.views_per_unit.toLocaleString()} views on their content.
                    </p>
                  </div>
                </div>
              )}

              {/* Step 3: Details */}
              {createStep === 3 && (
                <div className="space-y-6 animate-fade-in-up">
                  <div>
                    <label className="label flex items-center gap-2">
                      <FileText size={16} className="text-indigo-500" />
                      Instructions for Creators
                    </label>
                    <textarea
                      className="input"
                      rows={4}
                      placeholder="What should creators include in their videos? Any specific requirements?"
                      value={formData.instructions}
                      onChange={(e) => setFormData({ ...formData, instructions: e.target.value })}
                    />
                  </div>

                  <div>
                    <label className="label">Platforms</label>
                    <div className="grid grid-cols-3 gap-3">
                      {['tiktok', 'instagram', 'youtube'].map((platform) => (
                        <button
                          key={platform}
                          type="button"
                          onClick={() => {
                            if (formData.platforms.includes(platform)) {
                              setFormData({
                                ...formData,
                                platforms: formData.platforms.filter((p) => p !== platform),
                              })
                            } else {
                              setFormData({ ...formData, platforms: [...formData.platforms, platform] })
                            }
                          }}
                          className={`p-4 rounded-xl border-2 transition-all ${
                            formData.platforms.includes(platform)
                              ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-900/20'
                              : 'border-gray-200 dark:border-gray-700 hover:border-indigo-200'
                          }`}
                        >
                          <div className="text-2xl mb-1">
                            {platform === 'tiktok' ? '🎵' : platform === 'instagram' ? '📸' : '🎬'}
                          </div>
                          <span className="text-sm font-medium capitalize">{platform}</span>
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Summary */}
                  <div className="p-4 bg-gray-50 dark:bg-gray-700/50 rounded-xl space-y-2">
                    <h4 className="font-semibold mb-3">Campaign Summary</h4>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Title</span>
                      <span className="font-medium">{formData.title || '-'}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Budget</span>
                      <span className="font-medium">${formData.total_budget}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Pay Rate</span>
                      <span className="font-medium">${formData.pay_per_unit} per {formData.views_per_unit} views</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Platforms</span>
                      <span className="font-medium capitalize">{formData.platforms.join(', ') || '-'}</span>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Footer */}
            <div className="p-6 border-t border-gray-100 dark:border-gray-700 flex gap-3">
              {createStep > 1 && (
                <button
                  onClick={() => setCreateStep(createStep - 1)}
                  className="btn btn-secondary"
                >
                  Back
                </button>
              )}
              <div className="flex-1" />
              {createStep < 3 ? (
                <button
                  onClick={() => setCreateStep(createStep + 1)}
                  disabled={createStep === 1 && !formData.title}
                  className="btn btn-primary"
                >
                  Continue
                </button>
              ) : (
                <button
                  onClick={() => createMutation.mutate()}
                  disabled={!formData.title || !formData.platforms.length || createMutation.isPending}
                  className="btn btn-primary flex items-center gap-2"
                >
                  {createMutation.isPending ? (
                    <>
                      <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                      Creating...
                    </>
                  ) : (
                    <>
                      <Sparkles size={18} />
                      Launch Campaign
                    </>
                  )}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
