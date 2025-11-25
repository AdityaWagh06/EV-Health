import React from 'react'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'
import { Line } from 'react-chartjs-2'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

function CycleChart({ cycleData, cycleName }) {
  if (!cycleData || !cycleData.voltage_V || cycleData.voltage_V.length === 0) {
    return <div className="text-white text-center py-8">No data available</div>
  }

  const voltageData = cycleData.voltage_V
  const capacityData = cycleData.capacity_charge_Ah

  const chartData = {
    labels: voltageData.slice(0, Math.min(100, voltageData.length)).map((_, i) => i),
    datasets: [
      {
        label: 'Voltage (V)',
        data: voltageData.slice(0, Math.min(100, voltageData.length)),
        borderColor: 'rgb(59, 130, 246)',
        backgroundColor: 'rgba(59, 130, 246, 0.1)',
        fill: true,
        tension: 0.4,
        pointRadius: 0,
      },
      {
        label: 'Capacity (Ah)',
        data: capacityData.slice(0, Math.min(100, capacityData.length)),
        borderColor: 'rgb(16, 185, 129)',
        backgroundColor: 'rgba(16, 185, 129, 0.1)',
        fill: true,
        tension: 0.4,
        pointRadius: 0,
        yAxisID: 'y1',
      }
    ]
  }

  const options = {
    responsive: true,
    maintainAspectRatio: true,
    aspectRatio: 2,
    plugins: {
      legend: {
        labels: {
          color: 'white',
          font: {
            size: 12,
            weight: 'bold'
          }
        },
        position: 'top',
      },
      tooltip: {
        backgroundColor: 'rgba(0, 0, 0, 0.8)',
        titleColor: 'white',
        bodyColor: 'white',
        borderColor: 'rgba(255, 255, 255, 0.2)',
        borderWidth: 1
      }
    },
    scales: {
      x: {
        ticks: {
          color: 'rgba(255, 255, 255, 0.7)',
          maxRotation: 0,
          maxTicksLimit: 10
        },
        grid: {
          color: 'rgba(255, 255, 255, 0.1)'
        }
      },
      y: {
        type: 'linear',
        position: 'left',
        ticks: {
          color: 'rgba(255, 255, 255, 0.7)'
        },
        grid: {
          color: 'rgba(255, 255, 255, 0.1)'
        },
        title: {
          display: true,
          text: 'Voltage (V)',
          color: 'white'
        }
      },
      y1: {
        type: 'linear',
        position: 'right',
        ticks: {
          color: 'rgba(255, 255, 255, 0.7)'
        },
        grid: {
          drawOnChartArea: false
        },
        title: {
          display: true,
          text: 'Capacity (Ah)',
          color: 'white'
        }
      }
    }
  }

  return (
    <div className="bg-white bg-opacity-5 rounded-xl p-4">
      <h3 className="text-white font-bold text-lg mb-4">{cycleName.replace('c', 'Cycle ')} - Voltage & Capacity</h3>
      <Line data={chartData} options={options} />
    </div>
  )
}

export default CycleChart

