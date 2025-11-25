import React, { useState } from 'react'
import Header from './components/Header'
import FileUploadSection from './components/FileUploadSection'
import DataPreview from './components/DataPreview'
import PredictionResult from './components/PredictionResult'
import LoadingSpinner from './components/LoadingSpinner'

function App() {
  const [cycleData, setCycleData] = useState({})
  const [prediction, setPrediction] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState(null)
  const [showPreview, setShowPreview] = useState(false)

  const handleDataUpload = (data) => {
    setCycleData(data)
    setShowPreview(true)
    setPrediction(null)
    setError(null)
  }

  const handlePredict = async () => {
    setIsLoading(true)
    setError(null)
    
    try {
      const response = await fetch('http://127.0.0.1:8000/predict', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        mode: 'cors', // Add CORS mode
        credentials: 'include', // Include credentials if needed
        body: JSON.stringify({
          battery_data: cycleData
        })
      })

      if (!response.ok) {
        if (response.status === 0) {
          throw new Error('Network error - CORS issue or server not running. Please check if the backend server is running and properly configured.')
        }
        const errorData = await response.json()
        throw new Error(errorData.detail || `Server error (${response.status})`)
      }

      const result = await response.json()
      setPrediction(result.predicted_cycle_life)
    } catch (err) {
      const errorMessage = err.message || 'Failed to connect to server. Please check if the backend is running.'
      setError(errorMessage)
      console.error('Prediction error:', err)
    } finally {
      setIsLoading(false)
    }
  }

  const handleReset = () => {
    setCycleData({})
    setPrediction(null)
    setError(null)
    setShowPreview(false)
  }

  return (
    <div className="min-h-screen">
      <Header />
      
      <div className="container mx-auto px-4 py-8">
        <div className="max-w-6xl mx-auto">
          
          {/* File Upload Section */}
          {!showPreview && (
            <FileUploadSection onDataUpload={handleDataUpload} />
          )}

          {/* Data Preview Section */}
          {showPreview && !isLoading && (
            <div className="space-y-6">
              <DataPreview data={cycleData} />
              
              {/* Action Buttons */}
              <div className="flex gap-4 justify-center">
                <button
                  onClick={handlePredict}
                  disabled={isLoading}
                  className="px-8 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transform hover:scale-105 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Predict Cycle Life
                </button>
                <button
                  onClick={handleReset}
                  className="px-8 py-3 bg-gray-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transform hover:scale-105 transition-all duration-200"
                >
                  Reset & Upload New Data
                </button>
              </div>
            </div>
          )}

          {/* Loading State */}
          {isLoading && (
            <div className="flex flex-col items-center justify-center py-20">
              <LoadingSpinner />
              <p className="mt-4 text-white text-lg">Analyzing battery data...</p>
            </div>
          )}

          {/* Prediction Result */}
          {prediction && !isLoading && (
            <PredictionResult 
              cycleLife={prediction} 
              onReset={handleReset}
            />
          )}

          {/* Error Display */}
          {error && (
            <div className="mt-6 bg-red-500 bg-opacity-10 backdrop-blur-lg border border-red-500 rounded-2xl p-6 animate-slide-up">
              <div className="flex items-center gap-3">
                <svg className="w-8 h-8 text-red-500" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                </svg>
                <div>
                  <h3 className="text-red-400 font-bold text-lg">Error</h3>
                  <p className="text-red-200">{error}</p>
                </div>
              </div>
            </div>
          )}

        </div>
      </div>
    </div>
  )
}

export default App

