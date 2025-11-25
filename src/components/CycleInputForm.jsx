import React, { useState } from 'react'

function CycleInputForm({ cycleNum, onDataChange, isComplete }) {
  const [rows, setRows] = useState([
    { voltage_V: '', current_A: '', time_s: '', capacity_charge_Ah: '' }
  ])

  const addRow = () => {
    setRows([...rows, { voltage_V: '', current_A: '', time_s: '', capacity_charge_Ah: '' }])
  }

  const removeRow = (index) => {
    if (rows.length > 1) {
      const newRows = rows.filter((_, i) => i !== index)
      setRows(newRows)
      updateData(newRows)
    }
  }

  const updateRow = (index, field, value) => {
    const newRows = [...rows]
    newRows[index][field] = value
    setRows(newRows)
    updateData(newRows)
  }

  const updateData = (rowsToProcess) => {
    const data = {
      voltage_V: [],
      current_A: [],
      time_s: [],
      capacity_charge_Ah: []
    }

    let hasValidData = false

    rowsToProcess.forEach(row => {
      const v = parseFloat(row.voltage_V)
      const c = parseFloat(row.current_A)
      const t = parseFloat(row.time_s)
      const cap = parseFloat(row.capacity_charge_Ah)

      if (!isNaN(v) && !isNaN(c) && !isNaN(t) && !isNaN(cap)) {
        data.voltage_V.push(v)
        data.current_A.push(c)
        data.time_s.push(t)
        data.capacity_charge_Ah.push(cap)
        hasValidData = true
      }
    })

    if (hasValidData && data.voltage_V.length > 0) {
      onDataChange(cycleNum, data)
    } else {
      onDataChange(cycleNum, null)
    }
  }

  return (
    <div className={`bg-white bg-opacity-10 backdrop-blur-lg rounded-2xl p-6 shadow-xl border-2 transition-all duration-300 ${
      isComplete 
        ? 'border-green-400 shadow-green-400/20' 
        : 'border-white border-opacity-20'
    }`}>
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className={`w-10 h-10 rounded-full flex items-center justify-center font-bold text-lg ${
            isComplete 
              ? 'bg-gradient-to-br from-green-400 to-emerald-500 text-white' 
              : 'bg-white bg-opacity-20 text-white'
          }`}>
            {cycleNum}
          </div>
          <h3 className="text-xl font-bold text-white">
            Cycle {cycleNum}
            {isComplete && (
              <span className="ml-2 text-green-400 text-sm">✓ Complete</span>
            )}
          </h3>
        </div>
        <button
          onClick={addRow}
          className="px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg font-semibold transition-all duration-200 flex items-center gap-2"
        >
          <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M10 5a1 1 0 011 1v3h3a1 1 0 110 2h-3v3a1 1 0 11-2 0v-3H6a1 1 0 110-2h3V6a1 1 0 011-1z" clipRule="evenodd" />
          </svg>
          Add Row
        </button>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="bg-white bg-opacity-10">
              <th className="px-3 py-2 text-left text-white text-sm font-semibold">#</th>
              <th className="px-3 py-2 text-left text-white text-sm font-semibold">Voltage (V)</th>
              <th className="px-3 py-2 text-left text-white text-sm font-semibold">Current (A)</th>
              <th className="px-3 py-2 text-left text-white text-sm font-semibold">Time (s)</th>
              <th className="px-3 py-2 text-left text-white text-sm font-semibold">Capacity (Ah)</th>
              <th className="px-3 py-2 text-left text-white text-sm font-semibold">Action</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={index} className="border-b border-white border-opacity-10">
                <td className="px-3 py-2 text-white text-sm">{index + 1}</td>
                <td className="px-3 py-2">
                  <input
                    type="number"
                    step="0.001"
                    placeholder="e.g., 2.5"
                    value={row.voltage_V}
                    onChange={(e) => updateRow(index, 'voltage_V', e.target.value)}
                    className="w-full px-2 py-1 bg-white bg-opacity-10 border border-white border-opacity-20 rounded text-white placeholder-gray-400 focus:outline-none focus:border-blue-400"
                  />
                </td>
                <td className="px-3 py-2">
                  <input
                    type="number"
                    step="0.001"
                    placeholder="e.g., 1.5"
                    value={row.current_A}
                    onChange={(e) => updateRow(index, 'current_A', e.target.value)}
                    className="w-full px-2 py-1 bg-white bg-opacity-10 border border-white border-opacity-20 rounded text-white placeholder-gray-400 focus:outline-none focus:border-blue-400"
                  />
                </td>
                <td className="px-3 py-2">
                  <input
                    type="number"
                    step="0.001"
                    placeholder="e.g., 0.0"
                    value={row.time_s}
                    onChange={(e) => updateRow(index, 'time_s', e.target.value)}
                    className="w-full px-2 py-1 bg-white bg-opacity-10 border border-white border-opacity-20 rounded text-white placeholder-gray-400 focus:outline-none focus:border-blue-400"
                  />
                </td>
                <td className="px-3 py-2">
                  <input
                    type="number"
                    step="0.001"
                    placeholder="e.g., 0.5"
                    value={row.capacity_charge_Ah}
                    onChange={(e) => updateRow(index, 'capacity_charge_Ah', e.target.value)}
                    className="w-full px-2 py-1 bg-white bg-opacity-10 border border-white border-opacity-20 rounded text-white placeholder-gray-400 focus:outline-none focus:border-blue-400"
                  />
                </td>
                <td className="px-3 py-2">
                  {rows.length > 1 && (
                    <button
                      onClick={() => removeRow(index)}
                      className="px-2 py-1 bg-red-500 hover:bg-red-600 text-white rounded text-sm transition-all duration-200"
                    >
                      ×
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default CycleInputForm

