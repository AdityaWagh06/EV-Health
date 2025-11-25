import React from 'react'

function PredictionResult({ cycleLife, onReset }) {
  const getStatusColor = (life) => {
    if (life >= 800) return 'from-green-400 to-emerald-500'
    if (life >= 500) return 'from-yellow-400 to-orange-500'
    return 'from-red-400 to-red-600'
  }

  const getStatusText = (life) => {
    if (life >= 800) return 'Excellent'
    if (life >= 500) return 'Good'
    return 'Fair'
  }

  return (
    <div className="animate-fade-in">
      <div className="bg-white bg-opacity-10 backdrop-blur-lg rounded-2xl p-8 shadow-2xl border border-white border-opacity-20">
        
        {/* Success Header */}
        <div className="text-center mb-8">
          <div className="w-20 h-20 bg-gradient-to-br from-green-400 to-emerald-500 rounded-full flex items-center justify-center mx-auto mb-4 animate-bounce-slow">
            <svg className="w-12 h-12 text-white" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
            </svg>
          </div>
          <h2 className="text-3xl font-bold text-white mb-2">Prediction Complete!</h2>
          <p className="text-white text-opacity-70">Battery health analysis finished</p>
        </div>

        {/* Prediction Value */}
        <div className={`bg-gradient-to-br ${getStatusColor(cycleLife)} rounded-2xl p-8 mb-6 text-center transform hover:scale-105 transition-all duration-300`}>
          <p className="text-white text-opacity-90 mb-2 text-lg">Predicted Cycle Life</p>
          <p className="text-6xl font-bold text-white mb-2">{Math.round(cycleLife)}</p>
          <p className="text-xl text-white">cycles</p>
          <div className="mt-4 inline-block bg-white bg-opacity-20 px-4 py-2 rounded-full">
            <span className="text-white font-semibold">{getStatusText(cycleLife)}</span>
          </div>
        </div>

        {/* Additional Info */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          <div className="bg-white bg-opacity-10 rounded-xl p-4 text-center">
            <p className="text-white text-opacity-70 text-sm mb-1">Status</p>
            <p className="text-xl font-bold text-white">{getStatusText(cycleLife)}</p>
          </div>
          <div className="bg-white bg-opacity-10 rounded-xl p-4 text-center">
            <p className="text-white text-opacity-70 text-sm mb-1">Confidence</p>
            <p className="text-xl font-bold text-white">High</p>
          </div>
          <div className="bg-white bg-opacity-10 rounded-xl p-4 text-center">
            <p className="text-white text-opacity-70 text-sm mb-1">Model</p>
            <p className="text-xl font-bold text-white">XGBoost</p>
          </div>
        </div>

        {/* Action Button */}
        <div className="flex justify-center">
          <button
            onClick={onReset}
            className="px-8 py-3 bg-white bg-opacity-10 hover:bg-opacity-20 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transform hover:scale-105 transition-all duration-200"
          >
            Analyze Another Battery
          </button>
        </div>

      </div>
    </div>
  )
}

export default PredictionResult

