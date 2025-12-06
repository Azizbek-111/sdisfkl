import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { affiliatesApi, customerApi } from '../../services/api'
import { ChevronRight, Store, DollarSign, TrendingUp, Wallet, QrCode, Sparkles } from 'lucide-react'
import LoadingSpinner from '../../components/LoadingSpinner'

export default function CustomerDashboard() {
  const { data: affiliates, isLoading: affiliatesLoading } = useQuery({
    queryKey: ['affiliates'],
    queryFn: () => affiliatesApi.getMyAffiliates(),
  })

  const { data: wallet } = useQuery({
    queryKey: ['wallet'],
    queryFn: () => customerApi.getWallet(),
  })

  if (affiliatesLoading) return <LoadingSpinner text="Loading your dashboard" />

  const walletData = wallet?.data || { balance: 0, total_earned: 0 }
  const totalEarned = affiliates?.data?.reduce(
    (sum: number, a: { total_earned: number }) => sum + (a.total_earned || 0),
    0
  ) || 0

  return (
    <div className="space-y-6">
      {/* Welcome Header */}
      <div className="animate-fade-in-down">
        <h1 className="text-2xl font-bold mb-1">
          Welcome back! <span className="animate-float inline-block">&#128075;</span>
        </h1>
        <p className="text-gray-500 dark:text-gray-400">
          Ready to create amazing content today?
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 gap-4 animate-fade-in-up">
        {/* Wallet Balance */}
        <div className="stat-card group">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center shadow-lg shadow-emerald-500/30 group-hover:scale-110 transition-transform">
              <Wallet size={20} className="text-white" />
            </div>
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400">Balance</span>
          </div>
          <p className="text-2xl font-bold text-gray-900 dark:text-white">
            ${walletData.balance?.toFixed(2) || '0.00'}
          </p>
          <div className="flex items-center gap-1 mt-1 text-emerald-600 dark:text-emerald-400 text-sm">
            <TrendingUp size={14} />
            <span>Available</span>
          </div>
        </div>

        {/* Total Earned */}
        <div className="stat-card group">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30 group-hover:scale-110 transition-transform">
              <DollarSign size={20} className="text-white" />
            </div>
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400">Earned</span>
          </div>
          <p className="text-2xl font-bold text-gray-900 dark:text-white">
            ${totalEarned.toFixed(2)}
          </p>
          <div className="flex items-center gap-1 mt-1 text-indigo-600 dark:text-indigo-400 text-sm">
            <Sparkles size={14} />
            <span>Lifetime</span>
          </div>
        </div>
      </div>

      {/* Quick Action - Scan QR */}
      <Link
        to="/customer/scan"
        className="block card-gradient relative overflow-hidden group animate-fade-in-up"
        style={{ animationDelay: '100ms' }}
      >
        <div className="absolute inset-0 bg-white/10 opacity-0 group-hover:opacity-100 transition-opacity" />
        <div className="relative flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold mb-1">Join New Campaign</h3>
            <p className="text-white/80 text-sm">Scan a QR code to start earning</p>
          </div>
          <div className="w-14 h-14 rounded-2xl bg-white/20 backdrop-blur-sm flex items-center justify-center group-hover:scale-110 group-hover:rotate-6 transition-all">
            <QrCode size={28} className="text-white" />
          </div>
        </div>
      </Link>

      {/* Affiliates Section */}
      <div className="animate-fade-in-up" style={{ animationDelay: '200ms' }}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold">My Affiliates</h2>
          {affiliates?.data?.length > 0 && (
            <span className="badge badge-info">{affiliates.data.length} cafes</span>
          )}
        </div>

        {affiliates?.data?.length === 0 ? (
          <div className="card empty-state">
            <div className="empty-state-icon animate-float">
              <Store size={32} />
            </div>
            <h3 className="text-lg font-semibold mb-2">No affiliates yet</h3>
            <p className="text-gray-500 dark:text-gray-400 mb-6 max-w-xs">
              Scan a cafe's QR code to become an affiliate and start earning money for your content!
            </p>
            <Link to="/customer/scan" className="btn btn-primary">
              <QrCode size={18} className="mr-2" />
              Scan QR Code
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {affiliates?.data?.map((affiliate: {
              id: string
              cafe_id: string
              cafe_name: string
              cafe_logo_url?: string
              active_campaigns_count: number
              total_earned: number
            }, index: number) => (
              <Link
                key={affiliate.id}
                to={`/customer/affiliate/${affiliate.cafe_id}`}
                className="card-interactive flex items-center justify-between animate-fade-in-up"
                style={{ animationDelay: `${(index + 1) * 75}ms` }}
              >
                <div className="flex items-center gap-4">
                  {affiliate.cafe_logo_url ? (
                    <img
                      src={affiliate.cafe_logo_url}
                      alt={affiliate.cafe_name}
                      className="w-14 h-14 rounded-xl object-cover ring-2 ring-gray-100 dark:ring-gray-700"
                    />
                  ) : (
                    <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-indigo-100 to-purple-100 dark:from-indigo-900/30 dark:to-purple-900/30 flex items-center justify-center">
                      <Store size={24} className="text-indigo-600 dark:text-indigo-400" />
                    </div>
                  )}
                  <div>
                    <h3 className="font-semibold text-gray-900 dark:text-white">
                      {affiliate.cafe_name}
                    </h3>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="badge badge-info">
                        {affiliate.active_campaigns_count} campaigns
                      </span>
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <div className="flex items-center justify-end text-emerald-600 dark:text-emerald-400 font-semibold">
                      <DollarSign size={16} />
                      <span>{affiliate.total_earned?.toFixed(2) || '0.00'}</span>
                    </div>
                    <span className="text-xs text-gray-500 dark:text-gray-400">earned</span>
                  </div>
                  <div className="w-8 h-8 rounded-full bg-gray-100 dark:bg-gray-700 flex items-center justify-center group-hover:bg-indigo-100 dark:group-hover:bg-indigo-900/30 transition-colors">
                    <ChevronRight size={18} className="text-gray-400 group-hover:text-indigo-600 dark:group-hover:text-indigo-400" />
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
