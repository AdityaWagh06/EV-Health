# EV Battery Health Predictor

A modern ML-based web application for predicting electric vehicle battery cycle life using XGBoost.

## Features

- 🎨 **Modern React UI** - Beautiful, responsive interface with animations
- 📊 **Data Visualization** - Interactive charts using Chart.js
- ✏️ **Manual Data Entry** - Input fields for battery cycle data
- 🧠 **ML Prediction** - Fast and accurate cycle life predictions
- 📱 **Responsive Design** - Works on desktop, tablet, and mobile

## Tech Stack

### Frontend
- **React 18** - Modern UI framework
- **Vite** - Fast build tool
- **Tailwind CSS** - Utility-first CSS
- **Chart.js** - Data visualization

### Backend
- **FastAPI** - High-performance API framework
- **XGBoost** - Machine learning model
- **NumPy & Pandas** - Data processing
- **SciPy** - Signal processing

## Installation & Setup

### Backend (FastAPI)

1. **Navigate to project directory**
```bash
cd evhealth
```

2. **Activate virtual environment**
```bash
# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

3. **Start the backend server**
```bash
python main.py
# OR
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Backend will be available at: `http://127.0.0.1:8000`

### Frontend (React)

1. **Install dependencies**
```bash
npm install
```

2. **Start development server**
```bash
npm run dev
```

Frontend will be available at: `http://localhost:3000`

3. **Build for production**
```bash
npm run build
```

## Usage

### Data Format

Enter data manually for cycles **2, 10, 20, 30, 40, and 50**.

Each cycle requires these 4 values per row:
- `voltage_V` - Battery voltage in Volts
- `current_A` - Current in Amperes  
- `time_s` - Time in seconds
- `capacity_charge_Ah` - Charge capacity in Ampere-hours

### Workflow

1. **Enter Data Manually** - Input values for the 6 required cycles
2. **Add Rows** - Click "+ Add Row" to add more data points
3. **Preview Data** - Review charts and statistics for each cycle
4. **Get Prediction** - Click "Predict Cycle Life" to run ML model
5. **View Results** - See predicted cycle count and health status

## API Endpoints

### POST `/predict`

Predicts battery cycle life from cycle data.

**Request Body:**
```json
{
  "battery_data": {
    "c2": {
      "voltage_V": [2.5, 2.6, ...],
      "current_A": [0.5, 0.5, ...],
      "time_s": [0, 1, 2, ...],
      "capacity_charge_Ah": [0, 0.1, ...]
    },
    "c10": { ... },
    "c20": { ... },
    "c30": { ... },
    "c40": { ... },
    "c50": { ... }
  }
}
```

**Response:**
```json
{
  "predicted_cycle_life": 750.5
}
```

## Project Structure

```
evhealth/
├── src/
│   ├── components/
│   │   ├── App.jsx              # Main app component
│   │   ├── Header.jsx            # Header with logo
│   │   ├── FileUploadSection.jsx # CSV upload interface
│   │   ├── CycleUploadBox.jsx    # Individual cycle upload
│   │   ├── DataPreview.jsx       # Data preview & stats
│   │   ├── CycleChart.jsx        # Chart visualization
│   │   ├── PredictionResult.jsx  # Results display
│   │   └── LoadingSpinner.jsx    # Loading animation
│   ├── main.jsx                  # React entry point
│   └── index.css                 # Global styles
├── main.py                       # FastAPI backend
├── package.json                  # Frontend dependencies
├── requirements.txt              # Python dependencies
├── index.html                    # HTML template
└── model files/                  # ML model artifacts
```

## Model Details

- **Algorithm**: XGBoost Gradient Boosting
- **Input Features**: ICA (Incremental Capacity Analysis) features from cycles 2, 10, 20, 30, 40, 50
- **Output**: Predicted cycle life (number of cycles)

## Development

### Adding New Features

1. Frontend components in `src/components/`
2. Backend endpoints in `main.py`
3. Styles in `src/index.css` and component files

### Testing

Test CSV parsing by uploading sample data files with the required columns.

## License

MIT License - Free to use and modify

## Author

Built with ❤️ for EV battery health monitoring

