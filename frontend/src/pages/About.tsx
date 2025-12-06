import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'

export default function About() {
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 px-4 py-8">
      <div className="max-w-2xl mx-auto">
        <Link to="/" className="inline-flex items-center text-primary-600 hover:underline mb-6">
          <ArrowLeft size={20} className="mr-2" />
          Back
        </Link>

        <div className="card mb-6">
          <h1 className="text-2xl font-bold mb-4">About UGC Platform</h1>
          <p className="text-gray-600 dark:text-gray-400 mb-4">
            UGC Platform connects content creators with local businesses. Create promotional videos
            for cafes and restaurants, and earn money based on your video views!
          </p>
        </div>

        <div className="card mb-6">
          <h2 className="text-xl font-bold mb-4">For Customers (Content Creators)</h2>
          <div className="space-y-3 text-gray-600 dark:text-gray-400">
            <p>
              <strong>1. Scan QR Codes:</strong> Visit participating cafes and scan their QR code to
              become an affiliate.
            </p>
            <p>
              <strong>2. Create Content:</strong> Post videos about the cafe on Instagram or TikTok.
            </p>
            <p>
              <strong>3. Submit Videos:</strong> Add your video links to the platform for review.
            </p>
            <p>
              <strong>4. Earn Money:</strong> Get paid based on video views! For example, 500 views
              might earn you 10,000 UZS.
            </p>
            <p>
              <strong>5. Withdraw:</strong> Once you reach the minimum threshold ($20), request a
              withdrawal to your preferred payment method.
            </p>
          </div>
        </div>

        <div className="card">
          <h2 className="text-xl font-bold mb-4">For Cafes (Businesses)</h2>
          <div className="space-y-3 text-gray-600 dark:text-gray-400">
            <p>
              <strong>1. Create Campaigns:</strong> Set up promotional campaigns with your budget
              and pay rates.
            </p>
            <p>
              <strong>2. Share QR Code:</strong> Display your unique QR code in your establishment
              for customers to scan.
            </p>
            <p>
              <strong>3. Review Content:</strong> Moderate video submissions and approve or reject
              them based on quality.
            </p>
            <p>
              <strong>4. Pay for Results:</strong> Only pay for approved videos based on actual
              view counts.
            </p>
            <p>
              <strong>5. Track ROI:</strong> Monitor your campaign performance and budget usage in
              real-time.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
