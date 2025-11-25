import React from 'react'

function Header() {
  return (
    <header className="bg-white bg-opacity-10 backdrop-blur-lg shadow-xl sticky top-0 z-50">
      <div className="container mx-auto px-4 py-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-gradient-to-br from-yellow-400 to-red-500 rounded-xl flex items-center justify-center">
              <svg className="w-7 h-7 text-white" fill="currentColor" viewBox="0 0 20 20">
                <path d="M4 3a2 2 0 100 4h12a2 2 0 100-4H4z" />
                <path fillRule="evenodd" d="M3 8h10v7a2 2 0 01-2 2H5a2 2 0 01-2-2V8zm5 3a1 1 0 011-1h2a1 1 0 110 2H9a1 1 0 01-1-1z" clipRule="evenodd" />
              </svg>
            </div>
            <div>
              <h1 className="text-3xl font-bold text-white">EV Battery Health Predictor</h1>
              <p className="text-white text-opacity-80 text-sm">Advanced ML-based cycle life prediction</p>
            </div>
          </div>
          <div className="hidden md:flex items-center gap-2 bg-white bg-opacity-10 px-4 py-2 rounded-full">
            <div className="w-3 h-3 bg-green-400 rounded-full animate-pulse"></div>
            <span className="text-white text-sm font-medium">API Connected</span>
          </div>
        </div>
      </div>
    </header>
  )
}

export default Header

