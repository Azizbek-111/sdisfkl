import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { authApi } from '../services/api'
import { Phone, User, Mail, Store, Sparkles, ArrowRight, Video, DollarSign, Users, TrendingUp } from 'lucide-react'

export default function Register() {
  const [role, setRole] = useState<'CUSTOMER' | 'CAFE'>('CUSTOMER')
  const [formData, setFormData] = useState({
    phone_number: '',
    full_name: '',
    email: '',
    business_name: '',
  })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      await authApi.register({
        phone_number: formData.phone_number,
        full_name: formData.full_name,
        role,
        email: formData.email || undefined,
        business_name: role === 'CAFE' ? formData.business_name : undefined,
      })
      navigate('/login')
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } }
      setError(error.response?.data?.detail || 'Registration failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      {/* Left Side - Branding */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-purple-600 via-indigo-600 to-blue-500 p-12 flex-col justify-between relative overflow-hidden">
        {/* Animated background elements */}
        <div className="absolute inset-0 overflow-hidden">
          <div className="absolute w-96 h-96 bg-white/10 rounded-full -top-20 -right-20 animate-float" />
          <div className="absolute w-72 h-72 bg-white/10 rounded-full bottom-20 left-10 animate-float" style={{ animationDelay: '1s' }} />
          <div className="absolute w-48 h-48 bg-white/5 rounded-full top-1/2 right-1/3 animate-float" style={{ animationDelay: '2s' }} />
        </div>

        {/* Content */}
        <div className="relative z-10">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-12 h-12 rounded-xl bg-white/20 backdrop-blur-sm flex items-center justify-center">
              <Sparkles size={24} className="text-white" />
            </div>
            <span className="text-2xl font-bold text-white">UGC Hub</span>
          </div>
        </div>

        <div className="relative z-10 text-white">
          <h1 className="text-5xl font-bold mb-6 leading-tight">
            {role === 'CUSTOMER' ? (
              <>
                Turn Your<br />
                <span className="text-white/80">Creativity Into Cash</span>
              </>
            ) : (
              <>
                Grow Your Brand<br />
                <span className="text-white/80">With UGC</span>
              </>
            )}
          </h1>
          <p className="text-xl text-white/80 max-w-md">
            {role === 'CUSTOMER'
              ? 'Create amazing content for local businesses and earn money for every view.'
              : 'Connect with talented creators who will promote your business on social media.'}
          </p>
        </div>

        {/* Benefits */}
        <div className="relative z-10 space-y-4">
          {role === 'CUSTOMER' ? (
            <>
              <div className="flex items-center gap-4 text-white/90">
                <div className="w-10 h-10 rounded-lg bg-white/20 flex items-center justify-center">
                  <Video size={20} />
                </div>
                <span>Create content you love</span>
              </div>
              <div className="flex items-center gap-4 text-white/90">
                <div className="w-10 h-10 rounded-lg bg-white/20 flex items-center justify-center">
                  <DollarSign size={20} />
                </div>
                <span>Earn per 1,000 views</span>
              </div>
              <div className="flex items-center gap-4 text-white/90">
                <div className="w-10 h-10 rounded-lg bg-white/20 flex items-center justify-center">
                  <TrendingUp size={20} />
                </div>
                <span>Withdraw anytime</span>
              </div>
            </>
          ) : (
            <>
              <div className="flex items-center gap-4 text-white/90">
                <div className="w-10 h-10 rounded-lg bg-white/20 flex items-center justify-center">
                  <Users size={20} />
                </div>
                <span>Access creator network</span>
              </div>
              <div className="flex items-center gap-4 text-white/90">
                <div className="w-10 h-10 rounded-lg bg-white/20 flex items-center justify-center">
                  <Video size={20} />
                </div>
                <span>Get authentic content</span>
              </div>
              <div className="flex items-center gap-4 text-white/90">
                <div className="w-10 h-10 rounded-lg bg-white/20 flex items-center justify-center">
                  <TrendingUp size={20} />
                </div>
                <span>Pay only for results</span>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Right Side - Form */}
      <div className="flex-1 flex items-center justify-center p-6 lg:p-12 gradient-mesh">
        <div className="w-full max-w-md">
          {/* Mobile Logo */}
          <div className="lg:hidden flex items-center justify-center gap-3 mb-8">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30">
              <Sparkles size={24} className="text-white" />
            </div>
            <span className="text-2xl font-bold bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent">
              UGC Hub
            </span>
          </div>

          <div className="card animate-scale-in">
            {/* Header */}
            <div className="text-center mb-6">
              <h2 className="text-2xl font-bold mb-2">Create Account</h2>
              <p className="text-gray-500 dark:text-gray-400">
                Join our growing community
              </p>
            </div>

            {/* Role Selection */}
            <div className="grid grid-cols-2 gap-3 mb-6">
              <button
                type="button"
                onClick={() => setRole('CUSTOMER')}
                className={`relative p-4 rounded-xl border-2 transition-all duration-300 ${
                  role === 'CUSTOMER'
                    ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-900/20'
                    : 'border-gray-200 dark:border-gray-700 hover:border-indigo-200 dark:hover:border-indigo-800'
                }`}
              >
                {role === 'CUSTOMER' && (
                  <div className="absolute top-2 right-2 w-5 h-5 rounded-full bg-indigo-500 flex items-center justify-center">
                    <svg className="w-3 h-3 text-white" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                  </div>
                )}
                <div className={`w-12 h-12 rounded-xl mb-3 flex items-center justify-center ${
                  role === 'CUSTOMER'
                    ? 'bg-gradient-to-br from-indigo-500 to-purple-600 text-white'
                    : 'bg-gray-100 dark:bg-gray-700 text-gray-500'
                }`}>
                  <Video size={24} />
                </div>
                <p className="font-semibold text-left">Creator</p>
                <p className="text-xs text-gray-500 dark:text-gray-400 text-left">Make content & earn</p>
              </button>

              <button
                type="button"
                onClick={() => setRole('CAFE')}
                className={`relative p-4 rounded-xl border-2 transition-all duration-300 ${
                  role === 'CAFE'
                    ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-900/20'
                    : 'border-gray-200 dark:border-gray-700 hover:border-indigo-200 dark:hover:border-indigo-800'
                }`}
              >
                {role === 'CAFE' && (
                  <div className="absolute top-2 right-2 w-5 h-5 rounded-full bg-indigo-500 flex items-center justify-center">
                    <svg className="w-3 h-3 text-white" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                  </div>
                )}
                <div className={`w-12 h-12 rounded-xl mb-3 flex items-center justify-center ${
                  role === 'CAFE'
                    ? 'bg-gradient-to-br from-indigo-500 to-purple-600 text-white'
                    : 'bg-gray-100 dark:bg-gray-700 text-gray-500'
                }`}>
                  <Store size={24} />
                </div>
                <p className="font-semibold text-left">Business</p>
                <p className="text-xs text-gray-500 dark:text-gray-400 text-left">Get UGC content</p>
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="label">Phone Number</label>
                <div className="relative">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                    <Phone size={20} />
                  </div>
                  <input
                    type="tel"
                    className="input pl-12"
                    placeholder="+1 234 567 8900"
                    value={formData.phone_number}
                    onChange={(e) => setFormData({ ...formData, phone_number: e.target.value })}
                    required
                  />
                </div>
              </div>

              <div>
                <label className="label">Full Name</label>
                <div className="relative">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                    <User size={20} />
                  </div>
                  <input
                    type="text"
                    className="input pl-12"
                    placeholder="John Doe"
                    value={formData.full_name}
                    onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                    required
                  />
                </div>
              </div>

              {role === 'CAFE' && (
                <div className="animate-fade-in-up">
                  <label className="label">Business Name</label>
                  <div className="relative">
                    <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                      <Store size={20} />
                    </div>
                    <input
                      type="text"
                      className="input pl-12"
                      placeholder="Your Cafe Name"
                      value={formData.business_name}
                      onChange={(e) => setFormData({ ...formData, business_name: e.target.value })}
                      required
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="label">Email (optional)</label>
                <div className="relative">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
                    <Mail size={20} />
                  </div>
                  <input
                    type="email"
                    className="input pl-12"
                    placeholder="email@example.com"
                    value={formData.email}
                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  />
                </div>
              </div>

              {error && (
                <div className="p-4 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-100 dark:border-red-900/50 animate-fade-in">
                  <p className="text-red-600 dark:text-red-400 text-sm">{error}</p>
                </div>
              )}

              <button
                type="submit"
                className="btn btn-primary w-full flex items-center justify-center gap-2"
                disabled={loading}
              >
                {loading ? (
                  <>
                    <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    Creating Account...
                  </>
                ) : (
                  <>
                    Create Account
                    <ArrowRight size={18} />
                  </>
                )}
              </button>
            </form>

            {/* Login Link */}
            <div className="mt-6 pt-6 border-t border-gray-100 dark:border-gray-700">
              <p className="text-center text-gray-600 dark:text-gray-400">
                Already have an account?{' '}
                <Link
                  to="/login"
                  className="font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
                >
                  Sign In
                </Link>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
