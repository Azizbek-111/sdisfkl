import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './contexts/AuthContext'

// Pages
import Login from './pages/Login'
import Register from './pages/Register'
import CustomerDashboard from './pages/customer/Dashboard'
import CustomerAffiliates from './pages/customer/Affiliates'
import CustomerAffiliateDetail from './pages/customer/AffiliateDetail'
import CustomerAccount from './pages/customer/Account'
import CustomerScan from './pages/customer/Scan'
import QRLanding from './pages/QRLanding'
import CafeDashboard from './pages/cafe/Dashboard'
import CafeCampaigns from './pages/cafe/Campaigns'
import CafeCampaignDetail from './pages/cafe/CampaignDetail'
import CafeAccount from './pages/cafe/Account'
import About from './pages/About'

// Components
import Layout from './components/Layout'
import LoadingSpinner from './components/LoadingSpinner'

function ProtectedRoute({ children, allowedRoles }: { children: React.ReactNode; allowedRoles?: string[] }) {
  const { isAuthenticated, isLoading, user } = useAuth()

  if (isLoading) {
    return <LoadingSpinner />
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  if (allowedRoles && user && !allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />
  }

  return <>{children}</>
}

function AppRoutes() {
  const { user, isLoading } = useAuth()

  if (isLoading) {
    return <LoadingSpinner />
  }

  // Redirect based on role
  const getDefaultRoute = () => {
    if (!user) return '/login'
    if (user.role === 'CAFE') return '/cafe'
    return '/customer'
  }

  return (
    <Routes>
      {/* Public routes */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/about" element={<About />} />
      <Route path="/qr/:qrCodeId" element={<QRLanding />} />

      {/* Customer routes */}
      <Route
        path="/customer"
        element={
          <ProtectedRoute allowedRoles={['CUSTOMER']}>
            <Layout role="CUSTOMER" />
          </ProtectedRoute>
        }
      >
        <Route index element={<CustomerDashboard />} />
        <Route path="affiliates" element={<CustomerAffiliates />} />
        <Route path="affiliate/:cafeId" element={<CustomerAffiliateDetail />} />
        <Route path="account" element={<CustomerAccount />} />
        <Route path="scan" element={<CustomerScan />} />
      </Route>

      {/* Cafe routes */}
      <Route
        path="/cafe"
        element={
          <ProtectedRoute allowedRoles={['CAFE']}>
            <Layout role="CAFE" />
          </ProtectedRoute>
        }
      >
        <Route index element={<CafeDashboard />} />
        <Route path="campaigns" element={<CafeCampaigns />} />
        <Route path="campaigns/:campaignId" element={<CafeCampaignDetail />} />
        <Route path="account" element={<CafeAccount />} />
      </Route>

      {/* Default redirect */}
      <Route path="/" element={<Navigate to={getDefaultRoute()} replace />} />
      <Route path="*" element={<Navigate to={getDefaultRoute()} replace />} />
    </Routes>
  )
}

function App() {
  return (
    <AuthProvider>
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
        <AppRoutes />
      </div>
    </AuthProvider>
  )
}

export default App
