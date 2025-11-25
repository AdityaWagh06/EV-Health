import React from 'react'

function CycleUploadBox({ cycleNum, onFileChange, isUploaded, error, fileCount }) {
  const handleChange = (e) => {
    const file = e.target.files?.[0]
    onFileChange(cycleNum, file)
  }

  return (
    <div className={`relative overflow-hidden rounded-xl transition-all duration-300 ${
      isUploaded 
        ? 'bg-gradient-to-br from-green-400 to-emerald-500' 
        : 'bg-white bg-opacity-10 backdrop-blur-lg'
    } shadow-lg hover:shadow-xl transform hover:scale-105 border-2 ${
      isUploaded ? 'border-green-300' : 'border-white border-opacity-20'
    }`}>
      <input
        type="file"
        id={`file-${cycleNum}`}
        accept=".csv"
        onChange={handleChange}
        className="hidden"
      />
      
      <label
        htmlFor={`file-${cycleNum}`}
        className="block p-6 cursor-pointer"
      >
        <div className="flex flex-col items-center text-center">
          {isUploaded ? (
            <>
              <div className="w-16 h-16 bg-white bg-opacity-20 rounded-full flex items-center justify-center mb-3">
                <svg className="w-8 h-8 text-white" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                </svg>
              </div>
              <h3 className="text-xl font-bold text-white mb-1">Cycle {cycleNum}</h3>
              <p className="text-white text-opacity-90 text-sm mb-2">
                {fileCount} data points
              </p>
              <span className="text-xs text-white text-opacity-75">Click to change</span>
            </>
          ) : (
            <>
              <div className="w-16 h-16 bg-white bg-opacity-20 rounded-full flex items-center justify-center mb-3">
                <svg className="w-8 h-8 text-white" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M2 6a2 2 0 012-2h12a2 2 0 012 2v8a2 2 0 01-2 2H4a2 2 0 01-2-2V6z" />
                  <path d="M12 6l-4 4-4-4" />
                </svg>
              </div>
              <h3 className="text-xl font-bold text-white mb-1">Cycle {cycleNum}</h3>
              <p className="text-white text-opacity-75 text-sm">Upload CSV</p>
            </>
          )}
        </div>
      </label>

      {error && (
        <div className="absolute inset-x-0 bottom-0 bg-red-600 text-white text-xs px-4 py-2 animate-slide-up">
          {error}
        </div>
      )}
    </div>
  )
}

export default CycleUploadBox

