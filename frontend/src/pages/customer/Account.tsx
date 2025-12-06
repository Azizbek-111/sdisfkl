import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { customerApi } from '../../services/api'
import { useAuth } from '../../contexts/AuthContext'
import {
  Wallet, ArrowDownCircle, Clock, CheckCircle, XCircle,
  User, Phone, Mail, DollarSign, TrendingUp, Sparkles,
  CreditCard, Building2, Smartphone, Bitcoin, X, ChevronRight
} from 'lucide-react'
import LoadingSpinner from '../../components/LoadingSpinner'

interface Withdrawal {
  id: string
  amount: number
  method: string
  status: string
  rejection_reason?: string
  created_at: string
}

const paymentMethods = [
  { id: 'bank_transfer', name: 'Bank Transfer', icon: Building2, color: 'from-blue-500 to-indigo-600' },
  { id: 'paypal', name: 'PayPal', icon: CreditCard, color: 'from-blue-400 to-blue-600' },
  { id: 'mobile_money', name: 'Mobile Money', icon: Smartphone, color: 'from-amber-500 to-orange-600' },
  { id: 'crypto', name: 'Crypto', icon: Bitcoin, color: 'from-purple-500 to-pink-600' },
]

export default function CustomerAccount() {
  const { user } = useAuth()
  const queryClient = useQueryClient()

  const [showWithdrawForm, setShowWithdrawForm] = useState(false)
  const [step, setStep] = useState(1)
  const [withdrawData, setWithdrawData] = useState({
    amount: 0,
    method: '',
    account_details: {} as Record<string, string>,
  })
  const [error, setError] = useState('')

  const { data: wallet, isLoading: walletLoading } = useQuery({
    queryKey: ['wallet'],
    queryFn: () => customerApi.getWallet(),
  })

  const { data: withdrawals, isLoading: withdrawalsLoading } = useQuery({
    queryKey: ['withdrawals'],
    queryFn: () => customerApi.getWithdrawals(),
  })

  const withdrawMutation = useMutation({
    mutationFn: () =>
      customerApi.createWithdrawal({
        amount: withdrawData.amount,
        method: withdrawData.method,
        account_details: withdrawData.account_details,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['wallet'] })
      queryClient.invalidateQueries({ queryKey: ['withdrawals'] })
      setShowWithdrawForm(false)
      setStep(1)
      setWithdrawData({ amount: 0, method: '', account_details: {} })
    },
    onError: (err: { response?: { data?: { detail?: string } } }) => {
      setError(err.response?.data?.detail || 'Withdrawal failed. Please try again.')
    },
  })

  if (walletLoading) return <LoadingSpinner text="Loading your account" />

  const walletData = wallet?.data
  const canWithdraw = (walletData?.balance || 0) >= 20

  const getStatusConfig = (status: string) => {
    switch (status) {
      case 'COMPLETED':
        return { icon: CheckCircle, color: 'text-emerald-500', bg: 'bg-emerald-100 dark:bg-emerald-900/30', label: 'Completed' }
      case 'REJECTED':
        return { icon: XCircle, color: 'text-red-500', bg: 'bg-red-100 dark:bg-red-900/30', label: 'Rejected' }
      default:
        return { icon: Clock, color: 'text-amber-500', bg: 'bg-amber-100 dark:bg-amber-900/30', label: 'Pending' }
    }
  }

  const closeModal = () => {
    setShowWithdrawForm(false)
    setStep(1)
    setWithdrawData({ amount: 0, method: '', account_details: {} })
    setError('')
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="animate-fade-in-down">
        <h1 className="text-2xl font-bold mb-1">
          Your Account <span className="animate-float inline-block">👤</span>
        </h1>
        <p className="text-gray-500 dark:text-gray-400">
          Manage your profile and withdrawals
        </p>
      </div>

      {/* Profile Card */}
      <div className="card relative overflow-hidden animate-fade-in-up">
        <div className="absolute -top-10 -right-10 w-32 h-32 bg-gradient-to-br from-indigo-500/20 to-purple-500/20 rounded-full blur-2xl" />

        <div className="relative flex items-center gap-4">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30">
            <User size={28} className="text-white" />
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-bold">{user?.full_name}</h2>
            <div className="flex items-center gap-4 mt-1 text-gray-500 dark:text-gray-400">
              <span className="flex items-center gap-1 text-sm">
                <Phone size={14} />
                {user?.phone_number}
              </span>
              {user?.email && (
                <span className="flex items-center gap-1 text-sm">
                  <Mail size={14} />
                  {user.email}
                </span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Wallet Card */}
      <div className="card relative overflow-hidden animate-fade-in-up" style={{ animationDelay: '50ms' }}>
        <div className="absolute inset-0 bg-gradient-to-br from-emerald-500/5 to-teal-500/5" />

        <div className="relative">
          <div className="flex items-center gap-4 mb-6">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center shadow-lg shadow-emerald-500/30 animate-pulse-glow">
              <Wallet size={28} className="text-white" />
            </div>
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Available Balance</p>
              <p className="text-4xl font-bold bg-gradient-to-r from-emerald-600 to-teal-600 bg-clip-text text-transparent">
                ${walletData?.balance?.toFixed(2) || '0.00'}
              </p>
            </div>
          </div>

          {/* Stats Grid */}
          <div className="grid grid-cols-2 gap-4 mb-6">
            <div className="p-4 rounded-xl bg-gradient-to-br from-emerald-50 to-teal-50 dark:from-emerald-900/20 dark:to-teal-900/20 border border-emerald-100 dark:border-emerald-800/50">
              <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400 mb-1">
                <TrendingUp size={16} />
                <span className="text-sm">Total Earned</span>
              </div>
              <p className="text-2xl font-bold text-emerald-700 dark:text-emerald-300">
                ${walletData?.total_earned?.toFixed(2) || '0.00'}
              </p>
            </div>
            <div className="p-4 rounded-xl bg-gradient-to-br from-indigo-50 to-purple-50 dark:from-indigo-900/20 dark:to-purple-900/20 border border-indigo-100 dark:border-indigo-800/50">
              <div className="flex items-center gap-2 text-indigo-600 dark:text-indigo-400 mb-1">
                <DollarSign size={16} />
                <span className="text-sm">Withdrawn</span>
              </div>
              <p className="text-2xl font-bold text-indigo-700 dark:text-indigo-300">
                ${walletData?.total_withdrawn?.toFixed(2) || '0.00'}
              </p>
            </div>
          </div>

          {/* Pending Withdrawals Alert */}
          {walletData?.pending_withdrawals > 0 && (
            <div className="p-4 rounded-xl bg-gradient-to-r from-amber-50 to-orange-50 dark:from-amber-900/20 dark:to-orange-900/20 border border-amber-200 dark:border-amber-800/50 mb-6 animate-fade-in">
              <div className="flex items-center gap-3">
                <Clock size={20} className="text-amber-600 dark:text-amber-400" />
                <p className="text-amber-800 dark:text-amber-200 font-medium">
                  ${walletData.pending_withdrawals.toFixed(2)} pending withdrawal
                </p>
              </div>
            </div>
          )}

          {/* Withdraw Button */}
          <button
            onClick={() => setShowWithdrawForm(true)}
            disabled={!canWithdraw}
            className={`w-full py-4 rounded-xl font-semibold flex items-center justify-center gap-3 transition-all ${
              canWithdraw
                ? 'bg-gradient-to-r from-emerald-500 to-teal-500 text-white hover:shadow-lg hover:shadow-emerald-500/30 hover:-translate-y-0.5'
                : 'bg-gray-200 dark:bg-gray-700 text-gray-400 cursor-not-allowed'
            }`}
          >
            <ArrowDownCircle size={22} />
            Request Withdrawal
            {canWithdraw && <Sparkles size={18} className="animate-pulse" />}
          </button>

          {!canWithdraw && (
            <p className="text-center text-gray-500 text-sm mt-3">
              Minimum withdrawal amount: <span className="font-semibold">$20.00</span>
            </p>
          )}
        </div>
      </div>

      {/* Withdrawal History */}
      <div className="animate-fade-in-up" style={{ animationDelay: '100ms' }}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold">Withdrawal History</h2>
          {withdrawals?.data?.length > 0 && (
            <span className="badge badge-info">{withdrawals.data.length} withdrawals</span>
          )}
        </div>

        {withdrawalsLoading ? (
          <LoadingSpinner />
        ) : withdrawals?.data?.length === 0 ? (
          <div className="card empty-state">
            <div className="empty-state-icon animate-float">
              <ArrowDownCircle size={32} />
            </div>
            <h3 className="text-lg font-semibold mb-2">No withdrawals yet</h3>
            <p className="text-gray-500 dark:text-gray-400 max-w-xs">
              When you withdraw your earnings, they'll appear here
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {withdrawals?.data?.map((w: Withdrawal, index: number) => {
              const status = getStatusConfig(w.status)
              const StatusIcon = status.icon
              return (
                <div
                  key={w.id}
                  className="card-interactive animate-fade-in-up"
                  style={{ animationDelay: `${(index + 1) * 50}ms` }}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className={`w-12 h-12 rounded-xl ${status.bg} flex items-center justify-center`}>
                        <StatusIcon size={24} className={status.color} />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-semibold">{status.label}</span>
                          <span className="badge badge-secondary text-xs">
                            {w.method.replace('_', ' ')}
                          </span>
                        </div>
                        <p className="text-sm text-gray-500 dark:text-gray-400">
                          {new Date(w.created_at).toLocaleDateString('en-US', {
                            month: 'short',
                            day: 'numeric',
                            year: 'numeric',
                          })}
                        </p>
                      </div>
                    </div>
                    <p className="text-xl font-bold">${w.amount.toFixed(2)}</p>
                  </div>
                  {w.rejection_reason && (
                    <div className="mt-3 p-3 rounded-lg bg-red-50 dark:bg-red-900/20 border border-red-100 dark:border-red-800/50">
                      <p className="text-sm text-red-600 dark:text-red-400">{w.rejection_reason}</p>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Withdraw Modal */}
      {showWithdrawForm && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-end sm:items-center justify-center z-50 p-4 animate-fade-in">
          <div className="bg-white dark:bg-gray-800 rounded-t-3xl sm:rounded-2xl w-full max-w-md max-h-[85vh] overflow-hidden animate-slide-in-up shadow-2xl">
            {/* Modal Header */}
            <div className="p-6 border-b border-gray-100 dark:border-gray-700">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-xl font-bold">Request Withdrawal</h3>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Step {step} of 2</p>
                </div>
                <button
                  onClick={closeModal}
                  className="w-10 h-10 rounded-full bg-gray-100 dark:bg-gray-700 flex items-center justify-center hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
                >
                  <X size={20} />
                </button>
              </div>

              {/* Step Indicator */}
              <div className="flex gap-2 mt-4">
                {[1, 2].map((s) => (
                  <div
                    key={s}
                    className={`flex-1 h-1.5 rounded-full transition-all ${
                      s <= step
                        ? 'bg-gradient-to-r from-emerald-500 to-teal-500'
                        : 'bg-gray-200 dark:bg-gray-700'
                    }`}
                  />
                ))}
              </div>
            </div>

            {/* Modal Content */}
            <div className="p-6 overflow-y-auto max-h-[60vh]">
              {error && (
                <div className="mb-4 p-4 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800/50 animate-fade-in">
                  <p className="text-red-600 dark:text-red-400 text-sm">{error}</p>
                </div>
              )}

              {step === 1 && (
                <div className="space-y-4 animate-fade-in">
                  <div>
                    <label className="label">Amount (USD)</label>
                    <div className="relative">
                      <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                        <DollarSign size={20} />
                      </div>
                      <input
                        type="number"
                        className="input pl-12 text-2xl font-bold"
                        min={20}
                        max={walletData?.balance || 0}
                        value={withdrawData.amount || ''}
                        onChange={(e) => setWithdrawData({ ...withdrawData, amount: parseFloat(e.target.value) })}
                        placeholder="0.00"
                      />
                    </div>
                    <p className="text-sm text-gray-500 mt-2">
                      Available: <span className="font-semibold text-emerald-600">${walletData?.balance?.toFixed(2) || '0.00'}</span>
                    </p>
                  </div>

                  <div>
                    <label className="label">Payment Method</label>
                    <div className="grid grid-cols-2 gap-3">
                      {paymentMethods.map((method) => {
                        const Icon = method.icon
                        return (
                          <button
                            key={method.id}
                            type="button"
                            onClick={() => setWithdrawData({ ...withdrawData, method: method.id })}
                            className={`p-4 rounded-xl border-2 transition-all ${
                              withdrawData.method === method.id
                                ? 'border-emerald-500 bg-emerald-50 dark:bg-emerald-900/20'
                                : 'border-gray-200 dark:border-gray-700 hover:border-emerald-200 dark:hover:border-emerald-800'
                            }`}
                          >
                            <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${method.color} flex items-center justify-center mb-2`}>
                              <Icon size={20} className="text-white" />
                            </div>
                            <p className="font-medium text-sm">{method.name}</p>
                          </button>
                        )
                      })}
                    </div>
                  </div>
                </div>
              )}

              {step === 2 && (
                <div className="space-y-4 animate-fade-in">
                  {withdrawData.method === 'bank_transfer' && (
                    <>
                      <div>
                        <label className="label">Bank Name</label>
                        <input
                          type="text"
                          className="input"
                          placeholder="Enter your bank name"
                          value={withdrawData.account_details.bank_name || ''}
                          onChange={(e) =>
                            setWithdrawData({
                              ...withdrawData,
                              account_details: { ...withdrawData.account_details, bank_name: e.target.value },
                            })
                          }
                        />
                      </div>
                      <div>
                        <label className="label">Account Number</label>
                        <input
                          type="text"
                          className="input font-mono"
                          placeholder="Enter account number"
                          value={withdrawData.account_details.account_number || ''}
                          onChange={(e) =>
                            setWithdrawData({
                              ...withdrawData,
                              account_details: { ...withdrawData.account_details, account_number: e.target.value },
                            })
                          }
                        />
                      </div>
                    </>
                  )}

                  {withdrawData.method === 'paypal' && (
                    <div>
                      <label className="label">PayPal Email</label>
                      <input
                        type="email"
                        className="input"
                        placeholder="your@email.com"
                        value={withdrawData.account_details.paypal_email || ''}
                        onChange={(e) =>
                          setWithdrawData({
                            ...withdrawData,
                            account_details: { ...withdrawData.account_details, paypal_email: e.target.value },
                          })
                        }
                      />
                    </div>
                  )}

                  {withdrawData.method === 'mobile_money' && (
                    <div>
                      <label className="label">Mobile Number</label>
                      <input
                        type="tel"
                        className="input"
                        placeholder="+1 234 567 8900"
                        value={withdrawData.account_details.mobile_number || ''}
                        onChange={(e) =>
                          setWithdrawData({
                            ...withdrawData,
                            account_details: { ...withdrawData.account_details, mobile_number: e.target.value },
                          })
                        }
                      />
                    </div>
                  )}

                  {withdrawData.method === 'crypto' && (
                    <div>
                      <label className="label">Wallet Address</label>
                      <input
                        type="text"
                        className="input font-mono text-sm"
                        placeholder="0x..."
                        value={withdrawData.account_details.wallet_address || ''}
                        onChange={(e) =>
                          setWithdrawData({
                            ...withdrawData,
                            account_details: { ...withdrawData.account_details, wallet_address: e.target.value },
                          })
                        }
                      />
                    </div>
                  )}

                  {/* Summary */}
                  <div className="p-4 rounded-xl bg-gray-50 dark:bg-gray-700/50 border border-gray-100 dark:border-gray-600">
                    <p className="text-sm text-gray-500 dark:text-gray-400 mb-2">Withdrawal Summary</p>
                    <div className="flex items-center justify-between">
                      <span className="font-medium">Amount</span>
                      <span className="text-2xl font-bold text-emerald-600">${withdrawData.amount.toFixed(2)}</span>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Modal Footer */}
            <div className="p-6 border-t border-gray-100 dark:border-gray-700 bg-gray-50 dark:bg-gray-800/50">
              <div className="flex gap-3">
                {step > 1 && (
                  <button
                    onClick={() => setStep(step - 1)}
                    className="btn btn-secondary flex-1"
                  >
                    Back
                  </button>
                )}
                {step < 2 ? (
                  <button
                    onClick={() => setStep(2)}
                    disabled={!withdrawData.amount || withdrawData.amount < 20 || !withdrawData.method}
                    className="btn btn-primary flex-1 flex items-center justify-center gap-2"
                  >
                    Continue
                    <ChevronRight size={18} />
                  </button>
                ) : (
                  <button
                    onClick={() => withdrawMutation.mutate()}
                    disabled={withdrawMutation.isPending}
                    className="btn btn-primary flex-1 flex items-center justify-center gap-2"
                  >
                    {withdrawMutation.isPending ? (
                      <>
                        <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                        Processing...
                      </>
                    ) : (
                      <>
                        <Sparkles size={18} />
                        Confirm Withdrawal
                      </>
                    )}
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
