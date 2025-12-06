import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { cafeApi } from '../../services/api'
import { useAuth } from '../../contexts/AuthContext'
import { Megaphone, ChevronRight, AlertCircle, DollarSign, TrendingUp, Clock, Plus, Sparkles, Users } from 'lucide-react'
import LoadingSpinner from '../../components/LoadingSpinner'

interface Campaign {
  id: string
  title: string
  status: string
  total_budget: number
  remaining_budget: number
  submissions_count: number
  pending_submissions_count: number
}

export default function CafeDashboard() {
  const { user } = useAuth()

  const { data: campaigns, isLoading } = useQuery({
    queryKey: ['cafe-campaigns'],
    queryFn: () => cafeApi.getCampaigns(),
  })

  if (isLoading) return <LoadingSpinner text="Loading dashboard" />

  const activeCampaigns = campaigns?.data?.filter((c: Campaign) => c.status === 'ACTIVE') || []
  const totalBudget = campaigns?.data?.reduce((sum: number, c: Campaign) => sum + c.total_budget, 0) || 0
  const totalRemaining = campaigns?.data?.reduce((sum: number, c: Campaign) => sum + c.remaining_budget, 0) || 0
  const totalPending = campaigns?.data?.reduce((sum: number, c: Campaign) => sum + c.pending_submissions_count, 0) || 0
  const totalSpent = totalBudget - totalRemaining

  const businessName = (user?.profile as Record<string, string>)?.business_name || 'Your Business'

  return (
    <div className="space-y-6">
      {/* Welcome Header */}
      <div className="animate-fade-in-down">
        <h1 className="text-2xl font-bold mb-1">
          Welcome back! <span className="animate-float inline-block">&#128640;</span>
        </h1>
        <p className="text-gray-500 dark:text-gray-400">
          Here's what's happening with {businessName}
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 gap-4 animate-fade-in-up">
        {/* Active Campaigns */}
        <div className="stat-card group">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30 group-hover:scale-110 transition-transform">
              <Megaphone size={20} className="text-white" />
            </div>
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400">Campaigns</span>
          </div>
          <p className="text-2xl font-bold text-gray-900 dark:text-white">
            {activeCampaigns.length}
          </p>
          <div className="flex items-center gap-1 mt-1 text-indigo-600 dark:text-indigo-400 text-sm">
            <Sparkles size={14} />
            <span>Active</span>
          </div>
        </div>

        {/* Pending Reviews */}
        <div className="stat-card group">
          <div className="flex items-center gap-3 mb-3">
            <div className={`w-10 h-10 rounded-xl flex items-center justify-center shadow-lg group-hover:scale-110 transition-transform ${
              totalPending > 0
                ? 'bg-gradient-to-br from-amber-500 to-orange-600 shadow-amber-500/30'
                : 'bg-gradient-to-br from-gray-400 to-gray-500 shadow-gray-500/30'
            }`}>
              <Clock size={20} className="text-white" />
            </div>
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400">Pending</span>
          </div>
          <p className="text-2xl font-bold text-gray-900 dark:text-white">
            {totalPending}
          </p>
          <div className={`flex items-center gap-1 mt-1 text-sm ${
            totalPending > 0 ? 'text-amber-600 dark:text-amber-400' : 'text-gray-500'
          }`}>
            <Users size={14} />
            <span>Reviews</span>
          </div>
        </div>

        {/* Budget Spent */}
        <div className="stat-card group">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-rose-500 to-pink-600 flex items-center justify-center shadow-lg shadow-rose-500/30 group-hover:scale-110 transition-transform">
              <DollarSign size={20} className="text-white" />
            </div>
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400">Spent</span>
          </div>
          <p className="text-2xl font-bold text-gray-900 dark:text-white">
            ${totalSpent.toFixed(0)}
          </p>
          <div className="flex items-center gap-1 mt-1 text-rose-600 dark:text-rose-400 text-sm">
            <TrendingUp size={14} />
            <span>of ${totalBudget.toFixed(0)}</span>
          </div>
        </div>

        {/* Remaining Budget */}
        <div className="stat-card group">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center shadow-lg shadow-emerald-500/30 group-hover:scale-110 transition-transform">
              <TrendingUp size={20} className="text-white" />
            </div>
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400">Available</span>
          </div>
          <p className="text-2xl font-bold text-gray-900 dark:text-white">
            ${totalRemaining.toFixed(0)}
          </p>
          <div className="flex items-center gap-1 mt-1 text-emerald-600 dark:text-emerald-400 text-sm">
            <Sparkles size={14} />
            <span>Budget left</span>
          </div>
        </div>
      </div>

      {/* Quick Action - Create Campaign */}
      <Link
        to="/cafe/campaigns"
        className="block card-gradient relative overflow-hidden group animate-fade-in-up"
        style={{ animationDelay: '100ms' }}
      >
        <div className="absolute inset-0 bg-white/10 opacity-0 group-hover:opacity-100 transition-opacity" />
        <div className="relative flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold mb-1">Create New Campaign</h3>
            <p className="text-white/80 text-sm">Start reaching more customers today</p>
          </div>
          <div className="w-14 h-14 rounded-2xl bg-white/20 backdrop-blur-sm flex items-center justify-center group-hover:scale-110 group-hover:rotate-6 transition-all">
            <Plus size={28} className="text-white" />
          </div>
        </div>
      </Link>

      {/* Pending Submissions Alert */}
      {totalPending > 0 && (
        <div
          className="card bg-gradient-to-r from-amber-50 to-orange-50 dark:from-amber-900/20 dark:to-orange-900/20 border border-amber-200 dark:border-amber-800/50 animate-fade-in-up"
          style={{ animationDelay: '150ms' }}
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-amber-500 to-orange-500 flex items-center justify-center shadow-lg shadow-amber-500/30 animate-bounce-subtle">
              <AlertCircle size={24} className="text-white" />
            </div>
            <div className="flex-1">
              <p className="font-semibold text-amber-800 dark:text-amber-200">
                {totalPending} Video{totalPending > 1 ? 's' : ''} Awaiting Review
              </p>
              <p className="text-sm text-amber-700/70 dark:text-amber-300/70">
                Review submissions to keep creators engaged
              </p>
            </div>
            <Link to="/cafe/campaigns" className="btn btn-secondary text-sm">
              Review
            </Link>
          </div>
        </div>
      )}

      {/* Active Campaigns */}
      <div className="animate-fade-in-up" style={{ animationDelay: '200ms' }}>
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-lg font-bold">Active Campaigns</h2>
          {activeCampaigns.length > 0 && (
            <Link
              to="/cafe/campaigns"
              className="text-indigo-600 dark:text-indigo-400 text-sm font-medium hover:underline flex items-center gap-1"
            >
              View All
              <ChevronRight size={16} />
            </Link>
          )}
        </div>

        {activeCampaigns.length === 0 ? (
          <div className="card empty-state">
            <div className="empty-state-icon animate-float">
              <Megaphone size={32} />
            </div>
            <h3 className="text-lg font-semibold mb-2">No active campaigns</h3>
            <p className="text-gray-500 dark:text-gray-400 mb-6 max-w-xs">
              Create your first campaign to start connecting with content creators!
            </p>
            <Link to="/cafe/campaigns" className="btn btn-primary">
              <Plus size={18} className="mr-2" />
              Create Campaign
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {activeCampaigns.slice(0, 3).map((campaign: Campaign, index: number) => (
              <Link
                key={campaign.id}
                to={`/cafe/campaigns/${campaign.id}`}
                className="card-interactive flex items-center justify-between animate-fade-in-up"
                style={{ animationDelay: `${(index + 1) * 75}ms` }}
              >
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-indigo-100 to-purple-100 dark:from-indigo-900/30 dark:to-purple-900/30 flex items-center justify-center">
                    <Megaphone size={22} className="text-indigo-600 dark:text-indigo-400" />
                  </div>
                  <div>
                    <h4 className="font-semibold text-gray-900 dark:text-white">{campaign.title}</h4>
                    <div className="flex items-center gap-3 mt-1">
                      <span className="badge badge-info">{campaign.submissions_count} submissions</span>
                      {campaign.pending_submissions_count > 0 && (
                        <span className="badge badge-warning">
                          {campaign.pending_submissions_count} pending
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <div className="flex items-center justify-end text-emerald-600 dark:text-emerald-400 font-semibold">
                      <DollarSign size={16} />
                      <span>{campaign.remaining_budget.toFixed(0)}</span>
                    </div>
                    <span className="text-xs text-gray-500 dark:text-gray-400">remaining</span>
                  </div>
                  <div className="w-8 h-8 rounded-full bg-gray-100 dark:bg-gray-700 flex items-center justify-center">
                    <ChevronRight size={18} className="text-gray-400" />
                  </div>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
