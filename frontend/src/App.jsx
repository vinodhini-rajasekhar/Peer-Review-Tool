import { useState, useEffect } from 'react'
import { Upload, FileText, CheckCircle, AlertCircle, Loader2, Stethoscope } from 'lucide-react'
import axios from 'axios'
import ReviewDisplay from './components/ReviewDisplay'
import ValidationResults from './components/ValidationResults'
import ScoreCard from './components/ScoreCard'

// Production (shared link): use same origin '' so /api hits same server
const API_BASE = import.meta.env.VITE_API_BASE ?? (import.meta.env.PROD ? '' : 'http://localhost:8000')

function App() {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [manuscriptId, setManuscriptId] = useState(null)
  const [generating, setGenerating] = useState(false)
  const [review, setReview] = useState(null)
  const [validation, setValidation] = useState(null)
  const [score, setScore] = useState(null)
  const [error, setError] = useState(null)
  const [backendConnected, setBackendConnected] = useState(true)

  // Check backend connection on mount
  useEffect(() => {
    const checkBackend = async () => {
      try {
        const response = await axios.get(`${API_BASE}/api/health`, { timeout: 5000 })
        setBackendConnected(true)
      } catch (err) {
        setBackendConnected(false)
        setError('Cannot connect to backend server. Please make sure the backend is running on http://localhost:8000')
      }
    }
    checkBackend()
  }, [])

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0]
    if (!selectedFile) {
      setError(null)
      setFile(null)
      return
    }
    if (selectedFile.type !== 'application/pdf' && !selectedFile.name.toLowerCase().endsWith('.pdf')) {
      setError('Please select a PDF file (.pdf)')
      setFile(null)
      return
    }
    const MAX_SIZE = 50 * 1024 * 1024
    if (selectedFile.size > MAX_SIZE) {
      setError(`File is too large. Maximum size is 50MB. Your file is ${(selectedFile.size / (1024 * 1024)).toFixed(2)}MB.`)
      setFile(null)
      return
    }
    if (selectedFile.size === 0) {
      setError('File is empty. Please select a valid PDF file.')
      setFile(null)
      return
    }
    setFile(selectedFile)
    setError(null)
  }

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a file first')
      return
    }
    setUploading(true)
    setError(null)
    setManuscriptId(null)
    try {
      const formData = new FormData()
      formData.append('file', file)
      const response = await axios.post(`${API_BASE}/api/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 120000,
      })
      if (response.data && response.data.manuscript_id) {
        setManuscriptId(response.data.manuscript_id)
        setError(null)
      } else {
        setError('Upload succeeded but no manuscript ID was returned')
      }
    } catch (err) {
      let errorMessage = 'Upload failed'
      if (err.response) {
        const detail = err.response.data?.detail
        errorMessage = Array.isArray(detail)
          ? detail.map((d) => d?.msg || d?.loc?.join('.') || String(d)).join('; ')
          : detail || err.response.data?.message || `Server error: ${err.response.status}`
      } else if (err.request) {
        errorMessage = 'No response from server. Please check if the backend is running on http://localhost:8000'
      } else if (err.code === 'ECONNABORTED') {
        errorMessage = 'Upload timed out. Please try again.'
      } else {
        errorMessage = err.message || 'Unknown error occurred'
      }
      setError(errorMessage)
    } finally {
      setUploading(false)
    }
  }

  const handleGenerateReview = async () => {
    if (!manuscriptId) {
      setError('Please upload a manuscript first')
      return
    }
    setGenerating(true)
    setError(null)
    setReview(null)
    setValidation(null)
    setScore(null)
    try {
      const response = await axios.post(`${API_BASE}/api/review`, { manuscript_id: manuscriptId })
      setReview(response.data.review)
      setValidation(response.data.validation_results)
      setScore(response.data.score)
    } catch (err) {
      let errorMessage = 'Review generation failed'
      if (err.response) {
        const detail = err.response.data?.detail
        errorMessage = Array.isArray(detail)
          ? detail.map((d) => d?.msg || d?.loc?.join('.') || String(d)).join('; ')
          : detail || err.response.data?.message || `Server error: ${err.response.status}`
      } else if (err.request) {
        errorMessage = 'No response from server. Please check if the backend is running.'
      } else {
        errorMessage = err.message || 'Unknown error occurred'
      }
      setError(errorMessage)
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div className="min-h-screen">
      {/* Header - medical gradient + tech UI texture */}
      <header className="relative overflow-hidden text-white shadow-lg">
        <div
          className="absolute inset-0 bg-cover bg-center bg-no-repeat opacity-[0.18]"
          style={{ backgroundImage: 'url(/medical-ui.png)' }}
        />
        <div className="absolute inset-0 bg-gradient-to-br from-medical-navy via-medical-navyLight to-medical-teal" />
        <div className="absolute inset-0 bg-gradient-to-t from-black/10 to-transparent" />
        <div className="relative container mx-auto px-6 py-7">
          <div className="flex items-center gap-4">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl bg-white/15 shadow-inner backdrop-blur-sm">
              <Stethoscope className="h-8 w-8 text-white drop-shadow-sm" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight drop-shadow-sm">PRS Peer Review System</h1>
              <p className="text-white/90 text-sm mt-1 font-medium">
                AI-powered manuscript review · Plastic & Reconstructive Surgery · Editorial standards
              </p>
            </div>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-6 py-8 max-w-4xl">
        {!backendConnected && (
          <div className="card mb-8 border-l-4 border-red-500 bg-red-50">
            <div className="flex items-center gap-2 text-red-800">
              <AlertCircle className="w-5 h-5 shrink-0" />
              <span className="font-medium text-sm">
                Backend server is not connected. Please make sure the backend is running on http://localhost:8000
              </span>
            </div>
          </div>
        )}

        <div className="card-medical mb-8">
          <h2 className="section-title mb-4 flex items-center gap-2">
            <Upload className="w-5 h-5 text-medical-teal" />
            Upload Manuscript
          </h2>
          <p className="text-medical-slateLight text-sm mb-4">
            Select a PDF manuscript to submit for peer review. Maximum file size: 50MB.
          </p>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-medical-slate mb-2">Select PDF Manuscript</label>
              <div className="flex flex-wrap items-center gap-3">
                <input
                  type="file"
                  accept=".pdf"
                  onChange={handleFileChange}
                  className="block w-full max-w-xs text-sm text-medical-slate file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border file:border-medical-border file:bg-medical-paper file:text-medical-navy file:text-sm file:font-semibold hover:file:bg-medical-paperAlt cursor-pointer"
                />
                {file && (
                  <div className="flex items-center gap-2 text-medical-slate">
                    <FileText className="w-5 h-5 text-medical-teal" />
                    <span className="font-medium text-sm">{file.name}</span>
                  </div>
                )}
              </div>
            </div>
            <button
              onClick={handleUpload}
              disabled={!file || uploading || !backendConnected}
              className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              {uploading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Uploading...
                </>
              ) : (
                <>
                  <Upload className="w-5 h-5" />
                  Upload Manuscript
                </>
              )}
            </button>
            {manuscriptId && (
              <div className="mt-4 p-4 rounded-lg bg-emerald-50 border border-emerald-200 flex items-center gap-2">
                <CheckCircle className="w-5 h-5 text-emerald-600 shrink-0" />
                <span className="font-medium text-emerald-800 text-sm">
                  Manuscript uploaded successfully · ID: {manuscriptId}
                </span>
              </div>
            )}
          </div>
        </div>

        {manuscriptId && (
          <div className="card-medical mb-8">
            <h2 className="section-title mb-4 flex items-center gap-2">
              <FileText className="w-5 h-5 text-medical-teal" />
              Generate Review
            </h2>
            <p className="text-medical-slateLight text-sm mb-4">
              Generate an AI peer review following PRS editorial standards.
            </p>
            <button
              onClick={handleGenerateReview}
              disabled={generating || !backendConnected}
              className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              {generating ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Generating Review...
                </>
              ) : (
                <>
                  <FileText className="w-5 h-5" />
                  Generate Peer Review
                </>
              )}
            </button>
          </div>
        )}

        {error && (
          <div className="card mb-8 border-l-4 border-red-500 bg-red-50">
            <div className="flex items-center gap-2 text-red-800">
              <AlertCircle className="w-5 h-5 shrink-0" />
              <span className="font-medium text-sm">{error}</span>
            </div>
          </div>
        )}

        {score && (
          <div className="mb-8">
            <ScoreCard score={score} />
          </div>
        )}

        {validation && (
          <div className="mb-8">
            <ValidationResults validation={validation} />
          </div>
        )}

        {review && <ReviewDisplay review={review} />}
      </main>

      <footer className="bg-medical-navy text-white mt-16 py-6">
        <div className="container mx-auto px-6 text-center max-w-4xl">
          <p className="text-medical-tealLight/80 text-sm">
            PRS Peer Review System · Following PRS Editorial Standards · For clinical and research manuscript review
          </p>
        </div>
      </footer>
    </div>
  )
}

export default App
