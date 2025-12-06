import { Outlet, NavLink, useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { Home, QrCode, User, LogOut, Megaphone, Settings, Sparkles } from 'lucide-react'
import { useState, useEffect } from 'react'

interface LayoutProps {
  role: 'CUSTOMER' | 'CAFE'
}

export default function Layout({ role }: LayoutProps) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false)
  const [scrolled, setScrolled] = useState(false)

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 10)
    }
    window.addEventListener('scroll', handleScroll)
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const customerNavItems = [
    { to: '/customer', icon: Home, label: 'Home' },
    { to: '/customer/scan', icon: QrCode, label: 'Scan' },
    { to: '/customer/account', icon: User, label: 'Account' },
  ]

  const cafeNavItems = [
    { to: '/cafe', icon: Home, label: 'Home' },
    { to: '/cafe/campaigns', icon: Megaphone, label: 'Campaigns' },
    { to: '/cafe/account', icon: Settings, label: 'Account' },
  ]

  const navItems = role === 'CUSTOMER' ? customerNavItems : cafeNavItems

  return (
    <div className="min-h-screen flex flex-col gradient-mesh">
      {/* Floating Header */}
      <header
        className={`fixed top-0 left-0 right-0 z-50 transition-all duration-500 ${
          scrolled
            ? 'py-2'
            : 'py-4'
        }`}
      >
        <div className="max-w-7xl mx-auto px-4">
          <div className={`flex items-center justify-between rounded-2xl px-5 py-3 transition-all duration-500 ${
            scrolled
              ? 'bg-white/80 dark:bg-gray-900/80 backdrop-blur-xl shadow-lg shadow-indigo-500/5 border border-gray-200/50 dark:border-gray-700/50'
              : 'bg-transparent'
          }`}>
            {/* Logo */}
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30 animate-pulse-glow">
                <Sparkles size={20} className="text-white" />
              </div>
              <div>
                <h1 className="text-lg font-bold bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent">
                  {role === 'CUSTOMER' ? 'UGC Hub' : (user?.profile as { business_name?: string })?.business_name || 'Cafe Hub'}
                </h1>
                <p className="text-xs text-gray-500 dark:text-gray-400 -mt-0.5">
                  {role === 'CUSTOMER' ? 'Create & Earn' : 'Grow Your Brand'}
                </p>
              </div>
            </div>

            {/* Navigation - Desktop/Tablet */}
            <nav className="hidden sm:flex items-center gap-1 bg-gray-100/80 dark:bg-gray-800/80 rounded-xl p-1">
              {navItems.map(({ to, icon: Icon, label }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/customer' || to === '/cafe'}
                  className={({ isActive }) =>
                    `flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all duration-300 ${
                      isActive
                        ? 'bg-white dark:bg-gray-700 text-indigo-600 dark:text-indigo-400 shadow-md'
                        : 'text-gray-600 dark:text-gray-400 hover:text-indigo-600 dark:hover:text-indigo-400'
                    }`
                  }
                >
                  <Icon size={18} />
                  <span className="text-sm">{label}</span>
                </NavLink>
              ))}

              {/* Logout button in nav */}
              <button
                onClick={() => setShowLogoutConfirm(true)}
                className="flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all duration-300 text-gray-600 dark:text-gray-400 hover:text-red-500 dark:hover:text-red-400"
              >
                <LogOut size={18} />
                <span className="text-sm">Logout</span>
              </button>
            </nav>

            {/* Mobile Logout Button */}
            <button
              onClick={() => setShowLogoutConfirm(true)}
              className="sm:hidden icon-btn"
            >
              <LogOut size={20} />
            </button>
          </div>
        </div>
      </header>

      {/* Spacer for fixed header */}
      <div className="h-24" />

      {/* Main Content */}
      <main className="flex-1 max-w-7xl mx-auto w-full px-4 py-6 pb-24 sm:pb-6">
        <div className="animate-fade-in-up">
          <Outlet />
        </div>
      </main>

      {/* Mobile Bottom Navigation */}
      <nav className="sm:hidden fixed bottom-0 left-0 right-0 z-50 px-4 pb-4">
        <div className="bg-white/90 dark:bg-gray-900/90 backdrop-blur-xl rounded-2xl shadow-2xl shadow-indigo-500/10 border border-gray-200/50 dark:border-gray-700/50 p-2">
          <div className="flex justify-around">
            {navItems.map(({ to, icon: Icon, label }, index) => {
              const isActive = location.pathname === to ||
                (to !== '/customer' && to !== '/cafe' && location.pathname.startsWith(to))

              return (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/customer' || to === '/cafe'}
                  className="flex-1"
                  style={{ animationDelay: `${index * 50}ms` }}
                >
                  <div className={`flex flex-col items-center py-2 px-3 rounded-xl transition-all duration-300 ${
                    isActive
                      ? 'bg-gradient-to-r from-indigo-500 to-purple-600 text-white shadow-lg shadow-indigo-500/30 scale-105'
                      : 'text-gray-500 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'
                  }`}>
                    <Icon size={22} className={isActive ? 'animate-bounce-subtle' : ''} />
                    <span className={`text-xs mt-1 font-medium ${isActive ? 'text-white' : ''}`}>
                      {label}
                    </span>
                  </div>
                </NavLink>
              )
            })}
          </div>
        </div>
      </nav>

      {/* Logout Confirmation Modal */}
      {showLogoutConfirm && (
        <div
          className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in"
          onClick={() => setShowLogoutConfirm(false)}
        >
          <div
            className="bg-white dark:bg-gray-800 rounded-3xl p-8 mx-4 max-w-sm w-full shadow-2xl animate-scale-in border border-gray-100 dark:border-gray-700"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="w-16 h-16 mx-auto mb-6 rounded-full bg-gradient-to-br from-red-100 to-rose-100 dark:from-red-900/30 dark:to-rose-900/30 flex items-center justify-center">
              <LogOut size={28} className="text-red-500" />
            </div>
            <h3 className="text-xl font-bold text-center mb-2">Leaving so soon?</h3>
            <p className="text-gray-500 dark:text-gray-400 text-center mb-8">
              Are you sure you want to log out of your account?
            </p>
            <div className="flex gap-3">
              <button
                onClick={() => setShowLogoutConfirm(false)}
                className="btn btn-secondary flex-1"
              >
                Stay
              </button>
              <button onClick={handleLogout} className="btn btn-danger flex-1">
                Logout
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
