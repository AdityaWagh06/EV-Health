import h5py
import numpy as np
import pandas as pd
from tqdm import tqdm
from scipy.signal import find_peaks, savgol_filter
from scipy.interpolate import interp1d
from scipy.integrate import simpson
from sklearn.preprocessing import StandardScaler
import xgboost as xgb
import joblib
import os
import warnings
warnings.filterwarnings('ignore')
import kagglehub

# --- CONFIGURATION ---
KAGGLE_DATASET_SLUG = "itshpark/data-driven-prediction-of-battery-cycle"
# Updated to only include files that actually exist in the dataset
EXPECTED_FILENAMES = [
    "2017-05-12_batchdata_updated_struct_errorcorrect.mat",
    "2018-04-12_batchdata_updated_struct_errorcorrect.mat"
]

# Model output files
MODEL_FILE = 'xgb_cycle_life_model.joblib'
SCALER_FILE = 'scaler.joblib'
METADATA_FILE = 'model_metadata.joblib'

# Feature Engineering Config
VOLTAGE_RESOLUTION = 0.005
VOLTAGE_MIN = 2.0
VOLTAGE_MAX = 3.6
SMOOTHING_WINDOW = 51
SMOOTHING_POLYORDER = 3
NUM_VOLTAGE_POINTS = int(np.round((VOLTAGE_MAX - VOLTAGE_MIN) / VOLTAGE_RESOLUTION)) + 1
CYCLES_TO_USE = [2, 10, 20, 30, 40, 50]

# Modeling Config
RANDOM_STATE = 42

# --- Kaggle Data Download ---
def download_kaggle_dataset(slug, expected_filenames):
    """
    Downloads dataset using Kaggle Hub, verifies files exist (searching subdirs),
    and returns a list of full paths to the expected files.
    """
    print(f"--- Attempting to download/locate dataset: {slug} using kagglehub ---")
    verified_file_paths = []
    try:
        print(f"Checking cache or downloading dataset via kagglehub...")
        downloaded_path = kagglehub.dataset_download(slug)
        print(f"Kaggle Hub located/downloaded dataset files to: {downloaded_path}")

        # Search for expected files within the downloaded path and subdirectories
        found_files = {}
        print("Verifying presence of expected files...")
        for root, _, files in os.walk(downloaded_path):
            for filename in files:
                if filename in expected_filenames:
                    full_path = os.path.join(root, filename)
                    if filename not in found_files:
                        found_files[filename] = full_path
                        print(f"  Found: {filename} at {full_path}")

        # Check if all expected files were found
        missing_files = []
        for expected_name in expected_filenames:
            if expected_name in found_files:
                verified_file_paths.append(found_files[expected_name])
            else:
                missing_files.append(expected_name)

        if not missing_files:
            print("All expected dataset files verified successfully.")
            return verified_file_paths
        else:
            print("ERROR: Some expected dataset files seem to be missing after kagglehub operation.")
            print(f"Missing expected files: {missing_files}")
            return None

    except ImportError:
        print("ERROR: kagglehub library not found. Please install: pip install kagglehub")
        return None
    except Exception as e:
        print(f"ERROR: Failed to download/locate Kaggle dataset via kagglehub.")
        print("Ensure your Kaggle API credentials (~/.kaggle/kaggle.json) are set up correctly.")
        print(f"Error details: {e}")
        return None

# --- Data Loading & Parsing Functions ---
def load_mat_file(path):
    """Loads a single .mat file using h5py."""
    try:
        h5_file = h5py.File(path, 'r')
        return h5_file
    except Exception as e:
        print(f"ERROR: Could not load {os.path.basename(path)}. {e}")
        return None

def decode_char_array(char_data):
    """Decodes a character array."""
    try:
        if isinstance(char_data, h5py.Dataset):
            codes = char_data[()].flatten()
        elif isinstance(char_data, np.ndarray):
            codes = char_data.flatten()
        else:
            codes = np.array(char_data).flatten()

        valid_codes = [int(c) for c in codes if 0 <= int(c) < 0x110000]
        return "".join(chr(c) for c in valid_codes)
    except Exception as e:
        return ""

def parse_batch_data(h5_file, batch_filename):
    """Parses a single batch file."""
    summary_data = []
    cycle_data = {}
    batch_errors = 0

    try:
        batch = h5_file['batch']
        required_keys = ['cycle_life', 'barcode', 'channel_id', 'policy', 'cycles']
        if not all(key in batch for key in required_keys):
            print(f"ERROR: Missing required keys in {batch_filename}.")
            return pd.DataFrame(), {}, {}, 1

        num_cells = batch['cycle_life'].shape[0]

        for i in range(num_cells):
            try:
                cycle_life_ref = batch['cycle_life'][i, 0]
                cycle_life = float(h5_file[cycle_life_ref][()])

                barcode_ref = batch['barcode'][i, 0]
                barcode_data = h5_file[barcode_ref][()]
                barcode_val = int(barcode_data.flatten()[0])

                channel_id_ref = batch['channel_id'][i, 0]
                channel_id_data = h5_file[channel_id_ref]
                channel_id_str = decode_char_array(channel_id_data)

                policy_ref = batch['policy'][i, 0]
                policy_data = h5_file[policy_ref]
                policy_str = decode_char_array(policy_data)

                cycles_ref = batch['cycles'][i, 0]
                cycles = h5_file[cycles_ref]

                batch_prefix = os.path.basename(batch_filename)[:10]
                battery_key = f"{batch_prefix}_b{barcode_val}_c{channel_id_str}"

                summary_data.append({
                    'battery_key': battery_key,
                    'cycle_life': cycle_life,
                    'charging_policy': policy_str,
                    'batch_file': batch_filename
                })

                battery_cycle_dict = {}

                if isinstance(cycles, h5py.Group) and 'V' in cycles and 'I' in cycles:
                    num_cycles = cycles['V'].shape[0]

                    for cycle_idx in range(num_cycles):
                        cycle_num_actual = cycle_idx + 1
                        if cycle_num_actual not in CYCLES_TO_USE:
                            continue
                        try:
                            v_ref = cycles['V'][cycle_idx, 0]
                            i_ref = cycles['I'][cycle_idx, 0]
                            t_ref = cycles['t'][cycle_idx, 0]
                            qc_ref = cycles['Qc'][cycle_idx, 0]

                            v_data = h5_file[v_ref][()].flatten()
                            i_data = h5_file[i_ref][()].flatten()
                            t_data = h5_file[t_ref][()].flatten()
                            qc_data = h5_file[qc_ref][()].flatten()

                            min_len = min(len(v_data), len(i_data), len(t_data), len(qc_data))
                            if min_len > 0:
                                cycle_df = pd.DataFrame({
                                    'voltage_V': v_data[:min_len],
                                    'current_A': i_data[:min_len],
                                    'time_s': t_data[:min_len],
                                    'capacity_charge_Ah': qc_data[:min_len]
                                })
                                battery_cycle_dict[f"c{cycle_num_actual}"] = cycle_df

                        except Exception:
                            continue

                cycle_data[battery_key] = battery_cycle_dict

            except Exception as e:
                batch_errors += 1

        summary_df = pd.DataFrame(summary_data)
        return summary_df, cycle_data, {}, batch_errors

    except Exception as e:
        print(f"ERROR: Failed to parse {batch_filename}. {e}")
        return pd.DataFrame(), {}, {}, 1

# --- ICA Calculation Function ---
def calculate_ica_curve(cycle_df, v_min=VOLTAGE_MIN, v_max=VOLTAGE_MAX):
    """Calculates the dQ/dV (Incremental Capacity) curve."""
    try:
        charge_data = cycle_df[cycle_df['current_A'] > 0].copy()
        if charge_data.empty:
            return None
        charge_data = charge_data.drop_duplicates(subset=['voltage_V'], keep='last')
        charge_data = charge_data.sort_values(by='voltage_V')
        if len(charge_data) < SMOOTHING_WINDOW:
            return None

        v_raw = charge_data['voltage_V'].values
        q_raw = charge_data['capacity_charge_Ah'].values

        try:
            window = min(SMOOTHING_WINDOW, len(v_raw) - (1 if len(v_raw) % 2 == 0 else 0))
            if window < SMOOTHING_POLYORDER + 1 or window < 3:
                return None
            v_smooth = savgol_filter(v_raw, window, SMOOTHING_POLYORDER)
            q_smooth = savgol_filter(q_raw, window, SMOOTHING_POLYORDER)
        except ValueError:
            return None

        dq = np.diff(q_smooth)
        dv = np.diff(v_smooth)
        stable_mask = np.abs(dv) > 1e-6
        if not np.any(stable_mask):
            return None

        dq = dq[stable_mask]
        dv = dv[stable_mask]
        v_dqdv = v_smooth[1:][stable_mask]
        if len(v_dqdv) < 2:
            return None

        dqdv = dq / dv
        if v_dqdv.min() >= v_dqdv.max():
            return None

        v_grid = np.linspace(v_min, v_max, NUM_VOLTAGE_POINTS)
        interp_func = interp1d(v_dqdv, dqdv, kind='linear', fill_value=0.0, bounds_error=False)
        dqdv_interp = interp_func(v_grid)
        dqdv_interp[dqdv_interp < 0] = 0

        if len(dqdv_interp) != NUM_VOLTAGE_POINTS:
            if abs(len(dqdv_interp) - NUM_VOLTAGE_POINTS) <= 1:
                if len(dqdv_interp) > NUM_VOLTAGE_POINTS:
                    dqdv_interp = dqdv_interp[:NUM_VOLTAGE_POINTS]
                else:
                    dqdv_interp = np.pad(dqdv_interp, (0, NUM_VOLTAGE_POINTS - len(dqdv_interp)), 'constant', constant_values=0.0)
            else:
                return None

        return pd.DataFrame({'voltage': v_grid[:NUM_VOLTAGE_POINTS], 'dQdV': dqdv_interp})
    except:
        return None

# --- Feature Extraction Functions ---
def extract_ica_features(ica_df, cycle_num):
    """Extracts features from an ICA curve."""
    prefix = f"c{cycle_num}_"
    feature_names = [
        "num_peaks", "main_peak_height", "main_peak_voltage", "main_peak_prominence",
        "second_peak_height", "second_peak_voltage", "peak_voltage_diff", "main_peak_width",
        "mean_dqdv", "max_dqdv", "std_dqdv", "skewness", "kurtosis", "total_area",
        "active_voltage_range", "active_voltage_start", "active_voltage_end", "median_voltage"
    ]
    features = {f"{prefix}{name}": np.nan for name in feature_names}
    if ica_df is None or ica_df.empty or ica_df['dQdV'].isnull().all():
        return features

    voltage = ica_df['voltage'].values
    dqdv = ica_df['dQdV'].values
    dqdv = dqdv[np.isfinite(dqdv)]
    if len(dqdv) == 0 or np.all(dqdv < 1e-6):
        return features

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
            if len(peak_prominences) > main_idx_in_peaks and not np.isnan(peak_prominences[main_idx_in_peaks]):
                features[f"{prefix}main_peak_prominence"] = peak_prominences[main_idx_in_peaks]
            if len(peak_widths) > main_idx_in_peaks and not np.isnan(peak_widths[main_idx_in_peaks]):
                features[f"{prefix}main_peak_width"] = peak_widths[main_idx_in_peaks]
            if len(peaks) > 1:
                second_idx_in_peaks = main_peak_order[1]
                features[f"{prefix}second_peak_height"] = peak_heights[second_idx_in_peaks]
                features[f"{prefix}second_peak_voltage"] = peak_voltages[second_idx_in_peaks]
                if not np.isnan(features[f"{prefix}main_peak_voltage"]) and not np.isnan(features[f"{prefix}second_peak_voltage"]):
                    features[f"{prefix}peak_voltage_diff"] = abs(features[f"{prefix}main_peak_voltage"] - features[f"{prefix}second_peak_voltage"])

        dqdv_nz = dqdv[dqdv > 1e-6]
        if len(dqdv_nz) > 1:
            features[f"{prefix}mean_dqdv"] = np.mean(dqdv_nz)
            features[f"{prefix}max_dqdv"] = np.max(dqdv_nz)
            features[f"{prefix}std_dqdv"] = np.std(dqdv_nz)
            dqdv_series = pd.Series(dqdv_nz)
            features[f"{prefix}skewness"] = dqdv_series.skew()
            features[f"{prefix}kurtosis"] = dqdv_series.kurt()
        if len(voltage) > 1:
            features[f"{prefix}total_area"] = simpson(dqdv, voltage)
        max_dqdv_val = features.get(f"{prefix}max_dqdv", np.nan)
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
        total_area_val = features.get(f"{prefix}total_area", np.nan)
        if pd.notna(total_area_val) and total_area_val > 1e-6 and len(voltage) > 1:
            dx = voltage[1] - voltage[0]
            cumulative_area = np.cumsum(dqdv) * dx
            median_idx = np.searchsorted(cumulative_area, total_area_val / 2.0)
            if median_idx < len(voltage):
                features[f"{prefix}median_voltage"] = voltage[median_idx]
    except Exception:
        pass
    return features

def extract_features_for_battery(battery_key, cycle_data, cycles_to_use):
    """Extracts ICA features for specified cycles."""
    battery_cycles = cycle_data.get(battery_key, {})
    all_features = {'battery_key': battery_key}
    for cycle_num in cycles_to_use:
        cycle_key = f"c{cycle_num}"
        cycle_df = battery_cycles.get(cycle_key)
        ica_df = calculate_ica_curve(cycle_df) if cycle_df is not None else None
        cycle_features = extract_ica_features(ica_df, cycle_num)
        all_features.update(cycle_features)
    return all_features

# --- Main Script Logic ---
if __name__ == "__main__":
    print("--- Starting Model Training and Saving Script ---")

    # 1. Download Data using Kaggle Hub
    verified_data_paths = download_kaggle_dataset(KAGGLE_DATASET_SLUG, EXPECTED_FILENAMES)
    if verified_data_paths is None:
        print("FATAL ERROR: Could not download or verify dataset files. Exiting.")
        exit()
    print(f"INFO: Using verified dataset file paths: {verified_data_paths}")

    # 2. Load and Parse All Batches
    print("\n--- Loading and Parsing All Batch Files ---")
    all_summary_data = []
    all_cycle_data = {}
    total_parse_errors = 0
    loaded_files_count = 0

    for data_path in verified_data_paths:
        batch_filename = os.path.basename(data_path)
        h5_file = load_mat_file(data_path)
        if h5_file:
            loaded_files_count += 1
            summary_df_batch, cycle_data_batch, _, batch_errors = parse_batch_data(h5_file, batch_filename)
            h5_file.close()
            total_parse_errors += batch_errors
            if not summary_df_batch.empty:
                all_summary_data.append(summary_df_batch)
            if cycle_data_batch:
                all_cycle_data.update(cycle_data_batch)
        else:
            total_parse_errors += 1
            print(f"WARNING: Failed to load {batch_filename}, skipping.")

    if not all_summary_data:
        print("FATAL ERROR: No summary data loaded from any batch file. Exiting.")
        exit()

    summary_df = pd.concat(all_summary_data, ignore_index=True).drop_duplicates(subset=['battery_key'], keep='first')
    final_keys = set(summary_df['battery_key'])
    cycle_data = {k: v for k, v in all_cycle_data.items() if k in final_keys}

    print(f"\n--- Data Loading Summary ---")
    print(f"Successfully loaded {loaded_files_count}/{len(verified_data_paths)} batch files.")
    print(f"Total parsing errors/warnings: {total_parse_errors}")
    print(f"Total unique batteries: {len(summary_df)}")
    print(f"Batteries with cycle data: {len(cycle_data)}")

    if len(cycle_data) == 0:
        print("FATAL ERROR: No cycle data was successfully parsed. Cannot extract features. Exiting.")
        exit()

    # 3. Extract Features
    print("\n--- Extracting ICA Features ---")
    feature_list = [extract_features_for_battery(key, cycle_data, CYCLES_TO_USE) for key in tqdm(cycle_data.keys(), desc="Extracting Features")]

    if not feature_list:
        print("FATAL ERROR: No features extracted. Exiting.")
        exit()

    features_df = pd.DataFrame(feature_list)
    summary_df['cycle_life'] = pd.to_numeric(summary_df['cycle_life'], errors='coerce')
    features_df = features_df.merge(summary_df[['battery_key', 'cycle_life']], on='battery_key', how='inner')
    features_df = features_df.dropna(subset=['cycle_life'])

    # 4. Prepare Data for Modeling
    print("\n--- Preparing Data for Modeling ---")
    if features_df.empty:
        print("FATAL ERROR: No valid data remaining after feature extraction and merging. Exiting.")
        exit()

    X = features_df.drop(['battery_key', 'cycle_life'], axis=1)
    y = features_df['cycle_life'].values

    X = X.replace([np.inf, -np.inf], np.nan)
    non_constant_cols = X.columns[X.nunique(dropna=False) > 1]
    all_nan_cols = X.columns[X.isnull().all()]
    cols_to_keep = non_constant_cols.difference(all_nan_cols)
    if len(cols_to_keep) < len(X.columns):
        dropped_count = len(X.columns) - len(cols_to_keep)
        print(f"INFO: Dropping {dropped_count} constant or all-NaN columns.")
    X = X[cols_to_keep]

    median_values = X.median()
    X = X.fillna(median_values)
    feature_names = X.columns.tolist()

    if X.isnull().sum().sum() > 0:
        print("FATAL ERROR: Still have NaNs after imputation. Exiting.")
        print(X.isnull().sum()[X.isnull().sum() > 0])
        exit()

    print(f"Final feature matrix shape: {X.shape}")

    # 5. Scale Data
    print("\n--- Scaling Data ---")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    print("Data scaling complete.")

    # 6. Train Final XGBoost Model
    print("\n--- Training Final XGBoost Model on All Data ---")
    xgb_model = xgb.XGBRegressor(
        objective='reg:squarederror',
        n_estimators=150, max_depth=4, learning_rate=0.08,
        subsample=0.7, colsample_bytree=0.7, gamma=0.2,
        reg_alpha=0.01, reg_lambda=1.0,
        random_state=RANDOM_STATE, n_jobs=-1
    )
    xgb_model.fit(X_scaled, y)
    print("Final model training complete!")

    # 7. Save Model, Scaler, Feature Names, and Medians
    print("\n--- Saving Model and Metadata ---")
    try:
        joblib.dump(xgb_model, MODEL_FILE)
        joblib.dump(scaler, SCALER_FILE)
        metadata = {
            'feature_names': feature_names,
            'median_values': median_values.to_dict()
        }
        joblib.dump(metadata, METADATA_FILE)
        print(f"Model saved to: {MODEL_FILE}")
        print(f"Scaler saved to: {SCALER_FILE}")
        print(f"Metadata saved to: {METADATA_FILE}")
        print("\nSUCCESS: Model training and saving complete.")
    except Exception as e:
        print(f"ERROR: Failed to save artifacts. {e}")

    print("\n--- Script Finished ---")