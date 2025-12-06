import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export interface User {
  id: string
  phone_number: string
  full_name: string
  role: 'CUSTOMER' | 'CAFE' | 'ADMIN'
  email?: string
  created_at: string
  profile?: Record<string, unknown>
}

export interface RegisterData {
  phone_number: string
  full_name: string
  role: 'CUSTOMER' | 'CAFE'
  email?: string
  business_name?: string
}

export interface LoginData {
  phone_number: string
}

export interface VerifyOTPData {
  phone_number: string
  otp: string
}

// Auth API
export const authApi = {
  register: (data: RegisterData) => api.post('/auth/register', data),
  requestOTP: (data: LoginData) => api.post('/auth/signin/request-otp', data),
  verifyOTP: (data: VerifyOTPData) => api.post<{ access_token: string }>('/auth/signin/verify-otp', data),
  getMe: () => api.get<User>('/auth/me'),
}

// Campaign QR response type
export interface CampaignQRInfo {
  campaign_id: string
  campaign_title: string
  campaign_description?: string
  campaign_instructions?: string
  hashtags?: string[]
  platforms: string[]
  views_per_unit: number
  pay_per_unit: number
  min_followers: number
  qr_code_id: string
  cafe_id: string
  cafe_name: string
  cafe_logo_url?: string
  cafe_city?: string
  cafe_country?: string
}

// QR API - looks up campaigns by QR code
export const qrApi = {
  getCampaignByQR: (qrCodeId: string) => api.get<CampaignQRInfo>(`/qr/${qrCodeId}`),
}

// Affiliates API
export const affiliatesApi = {
  createLink: (qrCodeId: string) => api.post('/affiliates/link', { qr_code_id: qrCodeId }),
  getMyAffiliates: () => api.get('/affiliates/my'),
}

// Customer API
export const customerApi = {
  getProfile: () => api.get('/customer/profile'),
  updateProfile: (data: Record<string, unknown>) => api.patch('/customer/profile', data),
  getWallet: () => api.get('/customer/wallet'),
  getWalletTransactions: () => api.get('/customer/wallet/transactions'),
  getWithdrawals: () => api.get('/customer/withdrawals'),
  createWithdrawal: (data: { amount: number; method: string; account_details: Record<string, unknown> }) =>
    api.post('/customer/withdrawals', data),
  getAffiliates: () => api.get('/customer/affiliates'),
  getAffiliateDetail: (cafeId: string) => api.get(`/customer/affiliate/${cafeId}`),
  getAffiliateVideos: (cafeId: string) => api.get(`/customer/affiliate/${cafeId}/videos`),
  submitVideo: (cafeId: string, data: { campaign_id: string; post_url: string; platform: string }) =>
    api.post(`/customer/affiliate/${cafeId}/videos`, data),
}

// Cafe API
export const cafeApi = {
  getProfile: () => api.get('/cafe/profile'),
  updateProfile: (data: Record<string, unknown>) => api.patch('/cafe/profile', data),
  getCampaigns: () => api.get('/cafe/campaigns'),
  createCampaign: (data: Record<string, unknown>) => api.post('/cafe/campaigns', data),
  updateCampaign: (id: string, data: Record<string, unknown>) => api.patch(`/cafe/campaigns/${id}`, data),
  getCampaignSubmissions: (id: string) => api.get(`/cafe/campaigns/${id}/submissions`),
  approveSubmission: (campaignId: string, submissionId: string, viewsCount: number) =>
    api.post(`/cafe/campaigns/${campaignId}/moderate/${submissionId}/approve`, { views_count: viewsCount }),
  eliminateSubmission: (campaignId: string, submissionId: string, reason: string) =>
    api.post(`/cafe/campaigns/${campaignId}/moderate/${submissionId}/eliminate`, { reason }),
}

export default api
