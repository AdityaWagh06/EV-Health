import React from 'react'

function LoadingSpinner() {
  return (
    <div className="relative w-20 h-20">
      <div className="absolute inset-0 border-4 border-white border-opacity-20 rounded-full"></div>
      <div className="absolute inset-0 border-4 border-white border-t-transparent rounded-full animate-spin"></div>
    </div>
  )
}

export default LoadingSpinner

