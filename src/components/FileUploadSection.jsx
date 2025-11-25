import React, { useState } from 'react'
import CycleInputForm from './CycleInputForm'

const REQUIRED_CYCLES = [2, 10, 20, 30, 40, 50]

function FileUploadSection({ onDataUpload }) {
  const [cycleData, setCycleData] = useState({})
  const [completedCycles, setCompletedCycles] = useState(new Set())

  const handleCycleData = (cycleNum, data) => {
    if (data && data.voltage_V && data.voltage_V.length > 0) {
      setCycleData(prev => ({
        ...prev,
        [`c${cycleNum}`]: data
      }))
      setCompletedCycles(prev => new Set([...prev, cycleNum]))
    } else {
      const newData = { ...cycleData }
      delete newData[`c${cycleNum}`]
      setCycleData(newData)
      setCompletedCycles(prev => {
        const updated = new Set(prev)
        updated.delete(cycleNum)
        return updated
      })
    }
  }

  const handleProcessAll = () => {
    if (completedCycles.size !== REQUIRED_CYCLES.length) {
      alert('Please enter data for all 6 cycles')
      return
    }

    onDataUpload(cycleData)
  }

  return (
    <div className="animate-fade-in">
      {/* Instructions Card */}
      <div className="bg-white bg-opacity-10 backdrop-blur-lg rounded-2xl p-6 mb-8 shadow-xl border border-white border-opacity-20">
        <h2 className="text-2xl font-bold text-white mb-4 flex items-center gap-2">
          <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
          </svg>
          Manual Data Entry
        </h2>
        <ul className="space-y-2 text-white text-opacity-90 text-sm">
          <li className="flex items-start gap-2">
            <span className="text-green-400 mt-1">✓</span>
            <span>Enter data for <strong>6 cycles</strong>: 2, 10, 20, 30, 40, 50</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-green-400 mt-1">✓</span>
            <span>Each row requires: <strong>voltage_V</strong>, <strong>current_A</strong>, <strong>time_s</strong>, <strong>capacity_charge_Ah</strong></span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-green-400 mt-1">✓</span>
            <span>Click <strong>+ Add Row</strong> to add more data points</span>
          </li>
        </ul>
        <div className="mt-4 bg-green-500 bg-opacity-20 rounded-lg p-3">
          <p className="text-green-200 text-sm">
            <strong>Progress:</strong> {completedCycles.size}/{REQUIRED_CYCLES.length} cycles completed
          </p>
        </div>
      </div>

      {/* Cycle Input Forms */}
      <div className="space-y-6">
        {REQUIRED_CYCLES.map(cycleNum => (
          <CycleInputForm
            key={cycleNum}
            cycleNum={cycleNum}
            onDataChange={handleCycleData}
            isComplete={completedCycles.has(cycleNum)}
          />
        ))}
      </div>

      {/* Process Button */}
      <div className="flex justify-center mt-8">
        <button
          onClick={handleProcessAll}
          disabled={completedCycles.size !== REQUIRED_CYCLES.length}
          className={`px-8 py-4 rounded-xl font-bold text-lg shadow-xl transform transition-all duration-200 ${
            completedCycles.size === REQUIRED_CYCLES.length
              ? 'bg-gradient-to-r from-green-500 to-emerald-600 text-white hover:scale-105 cursor-pointer'
              : 'bg-gray-400 bg-opacity-50 text-gray-300 cursor-not-allowed'
          }`}
        >
          {completedCycles.size === REQUIRED_CYCLES.length ? (
            <span className="flex items-center gap-2">
              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
              </svg>
              All Cycles Ready - Continue to Preview
            </span>
          ) : (
            `${completedCycles.size}/6 Cycles Completed`
          )}
        </button>
      </div>
    </div>
  )
}

export default FileUploadSection
