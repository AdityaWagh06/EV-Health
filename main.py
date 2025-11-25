from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List
import numpy as np
import pandas as pd
import joblib
import xgboost as xgb
from scipy.signal import find_peaks, savgol_filter
from scipy.interpolate import interp1d
from scipy.integrate import simpson
import traceback
import os

# --- CONFIGURATION (Must match save_model.py) ---
MODEL_FILE = 'xgb_cycle_life_model.joblib'
SCALER_FILE = 'scaler.joblib'
METADATA_FILE = 'model_metadata.joblib'

VOLTAGE_RESOLUTION = 0.005
VOLTAGE_MIN = 2.0
VOLTAGE_MAX = 3.6
SMOOTHING_WINDOW = 51
SMOOTHING_POLYORDER = 3
NUM_VOLTAGE_POINTS = int(np.round((VOLTAGE_MAX - VOLTAGE_MIN) / VOLTAGE_RESOLUTION)) + 1
CYCLES_TO_USE = [2, 10, 20, 30, 40, 50]

# --- Global Variables ---
model = None
scaler = None
feature_names = None
median_values = None

# --- Load Model and Metadata at Startup ---
def load_artifacts():
    global model, scaler, feature_names, median_values
    try:
        print("--- Loading model and metadata ---")
        if not all(os.path.exists(f) for f in [MODEL_FILE, SCALER_FILE, METADATA_FILE]):
             raise FileNotFoundError("One or more required artifact files (.joblib) not found.")

        model = joblib.load(MODEL_FILE)
        scaler = joblib.load(SCALER_FILE)
        metadata = joblib.load(METADATA_FILE)
        feature_names = metadata['feature_names']
        # Convert dict back to Series for easy fillna
        median_values = pd.Series(metadata['median_values'])
        print("SUCCESS: Model, scaler, and metadata loaded.")
    except FileNotFoundError as fnf_err:
        print(f"FATAL ERROR: {fnf_err}")
        print(f"Please run 'save_model.py' first to generate {MODEL_FILE}, {SCALER_FILE}, and {METADATA_FILE}.")
        # Depending on deployment strategy, you might exit or raise a specific exception
        raise RuntimeError("API cannot start without model artifacts.") from fnf_err
    except Exception as e:
        print(f"FATAL ERROR: Failed to load model/scaler/metadata. {e}")
        raise RuntimeError("API failed to load artifacts.") from e

# --- FastAPI App Initialization ---
app = FastAPI(title="Battery Cycle Life Prediction API", version="1.0.0")

# --- CORS Configuration (IMPORTANT FOR REACT FRONTEND) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"],  # React dev server ports
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all headers
)

# --- Pydantic Models for Request Body Validation ---
class CycleData(BaseModel):
    voltage_V: List[float]
    current_A: List[float]
    time_s: List[float]
    capacity_charge_Ah: List[float]

# Use Field alias to allow keys like "c2" which are not valid Python identifiers
class BatteryDataInput(BaseModel):
    battery_data: Dict[str, CycleData] = Field(..., alias='battery_data')

class PredictionResponse(BaseModel):
    predicted_cycle_life: float

# --- ICA and Feature Extraction Functions (Copied/adapted from save_model.py) ---
def calculate_ica_curve(cycle_df, v_min=VOLTAGE_MIN, v_max=VOLTAGE_MAX):
    """Calculates the dQ/dV curve."""
    try:
        charge_data = cycle_df[cycle_df['current_A'] > 0].copy()
        if charge_data.empty: return None
        charge_data = charge_data.drop_duplicates(subset=['voltage_V'], keep='last')
        charge_data = charge_data.sort_values(by='voltage_V')
        if len(charge_data) < SMOOTHING_WINDOW: return None

        v_raw = charge_data['voltage_V'].values
        q_raw = charge_data['capacity_charge_Ah'].values

        try:
            window = min(SMOOTHING_WINDOW, len(v_raw) - (1 if len(v_raw) % 2 == 0 else 0))
            if window < SMOOTHING_POLYORDER + 1 or window < 3: return None
            v_smooth = savgol_filter(v_raw, window, SMOOTHING_POLYORDER)
            q_smooth = savgol_filter(q_raw, window, SMOOTHING_POLYORDER)
        except ValueError: return None

        dq = np.diff(q_smooth)
        dv = np.diff(v_smooth)
        stable_mask = np.abs(dv) > 1e-6
        if not np.any(stable_mask): return None

        dq = dq[stable_mask]
        dv = dv[stable_mask]
        v_dqdv = v_smooth[1:][stable_mask]
        if len(v_dqdv) < 2: return None

        dqdv = dq / dv
        if v_dqdv.min() >= v_dqdv.max(): return None

        v_grid = np.linspace(v_min, v_max, NUM_VOLTAGE_POINTS)
        interp_func = interp1d(v_dqdv, dqdv, kind='linear', fill_value=0.0, bounds_error=False)
        dqdv_interp = interp_func(v_grid)
        dqdv_interp[dqdv_interp < 0] = 0

        if len(dqdv_interp) != NUM_VOLTAGE_POINTS:
            if abs(len(dqdv_interp) - NUM_VOLTAGE_POINTS) <= 1:
                if len(dqdv_interp) > NUM_VOLTAGE_POINTS: dqdv_interp = dqdv_interp[:NUM_VOLTAGE_POINTS]
                else: dqdv_interp = np.pad(dqdv_interp, (0, NUM_VOLTAGE_POINTS - len(dqdv_interp)), 'constant', constant_values=0.0)
            else: return None

        return pd.DataFrame({'voltage': v_grid[:NUM_VOLTAGE_POINTS], 'dQdV': dqdv_interp})
    except: return None

def extract_ica_features(ica_df, cycle_num):
    """Extracts features from an ICA curve."""
    prefix = f"c{cycle_num}_"
    feature_names_local = [
        "num_peaks", "main_peak_height", "main_peak_voltage", "main_peak_prominence",
        "second_peak_height", "second_peak_voltage", "peak_voltage_diff", "main_peak_width",
        "mean_dqdv", "max_dqdv", "std_dqdv", "skewness", "kurtosis", "total_area",
        "active_voltage_range", "active_voltage_start", "active_voltage_end", "median_voltage"
    ]
    features = {f"{prefix}{name}": np.nan for name in feature_names_local}
    if ica_df is None or ica_df.empty or ica_df['dQdV'].isnull().all(): return features

    voltage = ica_df['voltage'].values
    dqdv = ica_df['dQdV'].values
    dqdv = dqdv[np.isfinite(dqdv)]
    if len(dqdv) == 0 or np.all(dqdv < 1e-6): return features

    try:
        peaks, properties = find_peaks(dqdv, prominence=0.1, width=1, height=0.01)
        features[f"{prefix}num_peaks"] = len(peaks)
        if len(peaks) > 0:
            peak_heights = dqdv[peaks]
            peak_voltages = voltage[peaks]
            peak_prominences = properties.get('prominences', np.array([np.nan]*len(peaks)))
            peak_widths = properties.get('widths', np.array([np.nan]*len(peaks)))
            main_peak_order = np.argsort(peak_heights)[::-1]
            main_idx_in_peaks = main_peak_order[0]
            features[f"{prefix}main_peak_height"] = peak_heights[main_idx_in_peaks]
            features[f"{prefix}main_peak_voltage"] = peak_voltages[main_idx_in_peaks]
            if len(peak_prominences) > main_idx_in_peaks: features[f"{prefix}main_peak_prominence"] = peak_prominences[main_idx_in_peaks]
            if len(peak_widths) > main_idx_in_peaks: features[f"{prefix}main_peak_width"] = peak_widths[main_idx_in_peaks]
            if len(peaks) > 1:
                second_idx_in_peaks = main_peak_order[1]
                features[f"{prefix}second_peak_height"] = peak_heights[second_idx_in_peaks]
                features[f"{prefix}second_peak_voltage"] = peak_voltages[second_idx_in_peaks]
                features[f"{prefix}peak_voltage_diff"] = abs(features[f"{prefix}main_peak_voltage"] - features[f"{prefix}second_peak_voltage"])

        dqdv_nz = dqdv[dqdv > 1e-6]
        if len(dqdv_nz) > 1:
            features[f"{prefix}mean_dqdv"] = np.mean(dqdv_nz)
            features[f"{prefix}max_dqdv"] = np.max(dqdv_nz)
            features[f"{prefix}std_dqdv"] = np.std(dqdv_nz)
            dqdv_series = pd.Series(dqdv_nz)
            features[f"{prefix}skewness"] = dqdv_series.skew()
            features[f"{prefix}kurtosis"] = dqdv_series.kurt()
        if len(voltage) > 1: features[f"{prefix}total_area"] = simpson(dqdv, voltage)
        max_dqdv_val = features[f"{prefix}max_dqdv"]
        if pd.notna(max_dqdv_val) and max_dqdv_val > 0:
            threshold = 0.1 * max_dqdv_val
            significant_indices = np.where(dqdv > threshold)[0]
            if len(significant_indices) > 1:
                features[f"{prefix}active_voltage_start"] = voltage[significant_indices[0]]
                features[f"{prefix}active_voltage_end"] = voltage[significant_indices[-1]]
                features[f"{prefix}active_voltage_range"] = features[f"{prefix}active_voltage_end"] - features[f"{prefix}active_voltage_start"]
            elif len(significant_indices) == 1:
                 features[f"{prefix}active_voltage_start"] = voltage[significant_indices[0]]
                 features[f"{prefix}active_voltage_end"] = voltage[significant_indices[0]]
                 features[f"{prefix}active_voltage_range"] = 0.0
        total_area_val = features[f"{prefix}total_area"]
        if pd.notna(total_area_val) and total_area_val > 1e-6 and len(voltage) > 1:
            dx = voltage[1] - voltage[0]
            cumulative_area = np.cumsum(dqdv) * dx
            median_idx = np.searchsorted(cumulative_area, total_area_val / 2.0)
            if median_idx < len(voltage): features[f"{prefix}median_voltage"] = voltage[median_idx]
    except Exception: pass
    return features


# --- API Endpoints ---
@app.on_event("startup")
async def startup_event():
    # Load model artifacts when the API starts
    load_artifacts()
    # Check if loading was successful
    if model is None or scaler is None or feature_names is None or median_values is None:
         print("FATAL ERROR: API could not load necessary artifacts on startup.")

@app.get('/')
async def home():
    return {"message": "XGBoost Battery Cycle Life Prediction API", "status": "running"}

@app.post('/predict', response_model=PredictionResponse)
async def predict_cycle_life(input_data: BatteryDataInput):
    """
    Predicts battery cycle life based on early cycle ICA features.
    Receives battery cycle data via JSON, processes it, and returns the prediction.
    """
    # Check if artifacts are loaded
    if model is None or scaler is None or feature_names is None or median_values is None:
        raise HTTPException(status_code=503, detail="Model artifacts not loaded. API is unavailable.")

    try:
        battery_cycles_input = input_data.battery_data # Access data via attribute
        print(f"INFO: Received prediction request for {len(battery_cycles_input)} cycles.")

        # --- Feature Engineering Pipeline ---
        all_features = {}
        processed_cycles_count = 0
        for cycle_num in CYCLES_TO_USE:
            cycle_key = f"c{cycle_num}"
            cycle_input_pydantic = battery_cycles_input.get(cycle_key)

            if cycle_input_pydantic:
                try:
                    # Convert Pydantic model to dict, then to DataFrame
                    cycle_input_dict = cycle_input_pydantic.model_dump() # Use model_dump for Pydantic v2
                    cycle_df = pd.DataFrame(cycle_input_dict)
                    # Ensure numeric types (Pydantic might handle this, but explicit check is safer)
                    required_cols = ['voltage_V', 'current_A', 'time_s', 'capacity_charge_Ah']
                    for col in required_cols:
                         cycle_df[col] = pd.to_numeric(cycle_df[col], errors='coerce')
                    cycle_df = cycle_df.dropna()

                    if cycle_df.empty:
                         print(f"WARNING: Cycle {cycle_key} DataFrame is empty after validation. Skipping.")
                         ica_df = None
                    else:
                         ica_df = calculate_ica_curve(cycle_df)
                         if ica_df is not None:
                             processed_cycles_count += 1
                except Exception as df_e:
                    print(f"ERROR: Failed to create DataFrame or calculate ICA for {cycle_key}. Error: {df_e}")
                    ica_df = None
            else:
                ica_df = None
                print(f"INFO: Data for cycle {cycle_key} not provided.")

            cycle_features = extract_ica_features(ica_df, cycle_num)
            all_features.update(cycle_features)

        print(f"INFO: Successfully processed {processed_cycles_count} cycles for feature extraction.")

        # --- Prepare Feature Vector ---
        feature_vector_df = pd.DataFrame([all_features])
        missing_cols = set(feature_names) - set(feature_vector_df.columns)
        for c in missing_cols: feature_vector_df[c] = np.nan
        feature_vector_df = feature_vector_df[feature_names] # Ensure correct order and features
        feature_vector_df = feature_vector_df.fillna(median_values) # Impute NaNs

        if feature_vector_df.isnull().sum().sum() > 0:
            print("ERROR: Feature vector contains NaNs after imputation.")
            raise HTTPException(status_code=500, detail="Internal server error during feature preparation.")

        # --- Scale and Predict ---
        scaled_features = scaler.transform(feature_vector_df)
        prediction = model.predict(scaled_features)
        predicted_cycle_life = float(prediction[0])

        print(f"INFO: Prediction successful. Predicted cycle life: {predicted_cycle_life:.2f}")

        return PredictionResponse(predicted_cycle_life=predicted_cycle_life)

    except HTTPException as http_err:
         # Re-raise HTTPExceptions to let FastAPI handle them
         raise http_err
    except Exception as e:
        print(f"ERROR during prediction: {e}")
        print(traceback.format_exc())
        # Raise HTTPException for internal errors
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

# --- Run FastAPI App (using uvicorn) ---
if __name__ == "__main__":
    import uvicorn
    print("--- Starting FastAPI Server with Uvicorn ---")
    # Load artifacts before starting the server if running directly
    try:
        load_artifacts()
        uvicorn.run(app, host="0.0.0.0", port=8000)
    except RuntimeError as load_err:
        print(f"API startup failed: {load_err}")
    except Exception as run_err:
        print(f"Error running Uvicorn: {run_err}")