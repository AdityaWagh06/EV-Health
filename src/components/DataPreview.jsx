import React, { useState } from 'react'
import CycleChart from './CycleChart'

function DataPreview({ data }) {
  const [selectedCycle, setSelectedCycle] = useState('c2')
  const cycles = ['c2', 'c10', 'c20', 'c30', 'c40', 'c50']

  return (
    <div className="bg-white bg-opacity-10 backdrop-blur-lg rounded-2xl p-6 shadow-xl border border-white border-opacity-20 animate-fade-in">
      <h2 className="text-2xl font-bold text-white mb-6 flex items-center gap-2">
        <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
          <path d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z" />
          <path fillRule="evenodd" d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm9.707 5.707a1 1 0 00-1.414-1.414L9 12.586l-1.293-1.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
        </svg>
        Data Preview
      </h2>

      {/* Cycle Selector */}
      <div className="flex flex-wrap gap-2 mb-6">
        {cycles.map(cycle => (
          <button
            key={cycle}
            onClick={() => setSelectedCycle(cycle)}
            className={`px-4 py-2 rounded-lg font-semibold transition-all duration-200 ${
              selectedCycle === cycle
                ? 'bg-gradient-to-r from-blue-500 to-purple-600 text-white shadow-lg scale-105'
                : 'bg-white bg-opacity-20 text-white hover:bg-opacity-30'
            }`}
          >
            {cycle.replace('c', 'Cycle ')}
          </button>
        ))}
      </div>

      {/* Chart */}
      {data[selectedCycle] && (
        <div className="space-y-4">
          <CycleChart 
            cycleData={data[selectedCycle]} 
            cycleName={selectedCycle}
          />
          
          {/* Stats */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-white bg-opacity-10 rounded-lg p-4 text-center">
              <p className="text-white text-opacity-70 text-sm mb-1">Voltage Range</p>
              <p className="text-xl font-bold text-white">
                {Math.min(...data[selectedCycle].voltage_V).toFixed(2)} - {Math.max(...data[selectedCycle].voltage_V).toFixed(2)}V
              </p>
            </div>
            <div className="bg-white bg-opacity-10 rounded-lg p-4 text-center">
              <p className="text-white text-opacity-70 text-sm mb-1">Current Range</p>
              <p className="text-xl font-bold text-white">
                {Math.min(...data[selectedCycle].current_A).toFixed(3)} - {Math.max(...data[selectedCycle].current_A).toFixed(3)}A
              </p>
            </div>
            <div className="bg-white bg-opacity-10 rounded-lg p-4 text-center">
              <p className="text-white text-opacity-70 text-sm mb-1">Data Points</p>
              <p className="text-xl font-bold text-white">{data[selectedCycle].voltage_V.length}</p>
            </div>
            <div className="bg-white bg-opacity-10 rounded-lg p-4 text-center">
              <p className="text-white text-opacity-70 text-sm mb-1">Max Capacity</p>
              <p className="text-xl font-bold text-white">
                {Math.max(...data[selectedCycle].capacity_charge_Ah).toFixed(3)}Ah
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default DataPreview

