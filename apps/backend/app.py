from flask import Flask, request, jsonify, send_file
import os
import numpy as np
import pandas as pd
import pyvista as pv
from scipy.spatial.transform import Rotation as R
from tqdm import tqdm
import pathlib
import time
import matplotlib
# Use non-interactive backend to avoid Tkinter main-loop errors on servers
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import tempfile
import subprocess
import uuid
from werkzeug.utils import secure_filename
import shutil
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size
app.config['UPLOAD_FOLDER'] = './uploads'
app.config['OUTPUT_FOLDER'] = './outputs'
app.config['CACHE_FOLDER'] = './data_cache'

# Create necessary folders
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)
os.makedirs(app.config['CACHE_FOLDER'], exist_ok=True)

# ----------------- Prediction artifacts & feature engineering -----------------
import tensorflow as tf
import pickle
import warnings
warnings.filterwarnings('ignore')


def remove_gravity_from_acc(acc_data, rot_data):
    """Remove gravity from acceleration data using rotation quaternions"""
    if isinstance(acc_data, pd.DataFrame):
        acc_values = acc_data[['acc_x', 'acc_y', 'acc_z']].values
    else:
        acc_values = np.asarray(acc_data)

    if isinstance(rot_data, pd.DataFrame):
        quat_values = rot_data[['rot_x', 'rot_y', 'rot_z', 'rot_w']].values
    else:
        quat_values = np.asarray(rot_data)

    n = acc_values.shape[0]
    linear_accel = np.zeros_like(acc_values, dtype=float)
    gravity_world = np.array([0.0, 0.0, 9.81], dtype=float)

    for i in range(n):
        q = quat_values[i]
        if q is None or np.all(np.isnan(q)) or np.all(np.isclose(q, 0)):
            linear_accel[i, :] = acc_values[i, :]
            continue
        try:
            rotation = R.from_quat(q)
            gravity_sensor_frame = rotation.inv().apply(gravity_world)
            linear_accel[i, :] = acc_values[i, :] - gravity_sensor_frame
        except Exception:
            linear_accel[i, :] = acc_values[i, :]

    return linear_accel


def calculate_angular_distance(rot_data):
    """Calculate angular distance between consecutive frames"""
    if isinstance(rot_data, pd.DataFrame):
        quat_values = rot_data[['rot_x', 'rot_y', 'rot_z', 'rot_w']].values
    else:
        quat_values = np.asarray(rot_data)

    n = quat_values.shape[0]
    angular_dist = np.zeros(n, dtype=float)

    for i in range(n - 1):
        q1 = quat_values[i]
        q2 = quat_values[i + 1]
        if (np.all(np.isnan(q1)) or np.all(np.isclose(q1, 0)) or
            np.all(np.isnan(q2)) or np.all(np.isclose(q2, 0))):
            angular_dist[i] = 0.0
            continue
        try:
            r1 = R.from_quat(q1)
            r2 = R.from_quat(q2)
            relative = r1.inv() * r2
            angle = np.linalg.norm(relative.as_rotvec())
            angular_dist[i] = float(angle)
        except Exception:
            angular_dist[i] = 0.0
    return angular_dist


def calculate_angular_velocity_from_quat(rot_data, time_delta=1/200.0):
    """Calculate angular velocity from quaternion data"""
    if isinstance(rot_data, pd.DataFrame):
        quat_values = rot_data[['rot_x', 'rot_y', 'rot_z', 'rot_w']].values
    else:
        quat_values = np.asarray(rot_data)

    n = quat_values.shape[0]
    ang_vel = np.zeros((n, 3), dtype=float)

    for i in range(n - 1):
        q_t = quat_values[i]
        q_t1 = quat_values[i + 1]
        if (np.all(np.isnan(q_t)) or np.all(np.isclose(q_t, 0)) or
            np.all(np.isnan(q_t1)) or np.all(np.isclose(q_t1, 0))):
            continue
        try:
            r_t = R.from_quat(q_t)
            r_t1 = R.from_quat(q_t1)
            delta = r_t.inv() * r_t1
            ang_vel[i, :] = delta.as_rotvec() / time_delta
        except Exception:
            continue
    return ang_vel


def create_advanced_features(df_seq_in):
    """Create advanced features from raw sensor data"""
    df_seq = df_seq_in.copy().reset_index(drop=True)

    # Ensure necessary columns exist
    for c in ['acc_x', 'acc_y', 'acc_z', 'rot_x', 'rot_y', 'rot_z', 'rot_w']:
        if c not in df_seq.columns:
            df_seq[c] = 0.0

    # Remove gravity
    linear_accel = remove_gravity_from_acc(
        df_seq[['acc_x','acc_y','acc_z']], 
        df_seq[['rot_x','rot_y','rot_z','rot_w']]
    )
    df_seq['linear_acc_x'] = linear_accel[:, 0]
    df_seq['linear_acc_y'] = linear_accel[:, 1]
    df_seq['linear_acc_z'] = linear_accel[:, 2]

    df_seq['linear_acc_mag'] = np.sqrt(
        df_seq['linear_acc_x']**2 + df_seq['linear_acc_y']**2 + df_seq['linear_acc_z']**2
    )
    df_seq['linear_acc_mag_jerk'] = df_seq['linear_acc_mag'].diff().fillna(0.0)

    # Angular velocity & distance
    angular_vel = calculate_angular_velocity_from_quat(df_seq[['rot_x','rot_y','rot_z','rot_w']])
    df_seq['angular_vel_x'] = angular_vel[:, 0]
    df_seq['angular_vel_y'] = angular_vel[:, 1]
    df_seq['angular_vel_z'] = angular_vel[:, 2]
    df_seq['angular_vel_mag'] = np.sqrt(
        df_seq['angular_vel_x']**2 + df_seq['angular_vel_y']**2 + df_seq['angular_vel_z']**2
    )
    df_seq['angular_distance'] = calculate_angular_distance(df_seq[['rot_x','rot_y','rot_z','rot_w']])

    # Quaternion diffs
    for col in ['rot_x', 'rot_y', 'rot_z', 'rot_w']:
        df_seq[f'{col}_diff'] = df_seq[col].diff().fillna(0.0)

    # Statistical moments
    for col in ['linear_acc_mag', 'linear_acc_mag_jerk', 'angular_distance']:
        try:
            skew_val = float(df_seq[col].skew())
            kurt_val = float(df_seq[col].kurtosis())
        except Exception:
            skew_val, kurt_val = 0.0, 0.0
        df_seq[f'{col}_skew'] = skew_val
        df_seq[f'{col}_kurt'] = kurt_val

    # ToF sensors aggregation
    tof_mean_cols = []
    for i in range(1, 6):
        pixel_cols = [f"tof_{i}_v{p}" for p in range(64)]
        if all(col in df_seq.columns for col in pixel_cols):
            tof_data = df_seq[pixel_cols].replace(-1, np.nan)
            df_seq[f'tof_{i}_mean'] = tof_data.mean(axis=1)
            df_seq[f'tof_{i}_std'] = tof_data.std(axis=1)
            df_seq[f'tof_{i}_min'] = tof_data.min(axis=1)
            df_seq[f'tof_{i}_max'] = tof_data.max(axis=1)
            df_seq[f'tof_{i}_median'] = tof_data.median(axis=1)
            df_seq[f'tof_{i}_range'] = df_seq[f'tof_{i}_max'] - df_seq[f'tof_{i}_min']

            # Spatial features
            reshaped = tof_data.values.reshape(-1, 8, 8)
            df_seq[f'tof_{i}_center'] = np.nanmean(reshaped[:, 3:5, 3:5], axis=(1, 2))
            top = np.nanmean(reshaped[:, 0, :], axis=1)
            bottom = np.nanmean(reshaped[:, -1, :], axis=1)
            left = np.nanmean(reshaped[:, :, 0], axis=1)
            right = np.nanmean(reshaped[:, :, -1], axis=1)
            df_seq[f'tof_{i}_edge'] = np.nanmean(np.vstack([top, bottom, left, right]).T, axis=1)

            tof_mean_cols.append(f'tof_{i}_mean')

    # Thermal sensors
    thm_cols = []
    for i in range(1, 6):
        if f'thm_{i}' in df_seq.columns:
            df_seq[f'thm_{i}_diff'] = df_seq[f'thm_{i}'].diff().fillna(0.0)
            df_seq[f'thm_{i}_rolling_mean'] = df_seq[f'thm_{i}'].rolling(window=5, center=True).mean().fillna(df_seq[f'thm_{i}'])
            thm_cols.append(f'thm_{i}')

    if tof_mean_cols:
        df_seq['tof_mean_std_across_sensors'] = df_seq[tof_mean_cols].std(axis=1)
    if thm_cols:
        df_seq['thm_std_across_sensors'] = df_seq[thm_cols].std(axis=1)

    df_seq = df_seq.fillna(0.0)
    return df_seq


def prepare_test_sequences(df, sequence_length, feature_cols):
    """Prepare sequences from test dataframe"""
    sequences = []
    sequence_ids = []
    
    # Group by sequence_id
    grouped = df.groupby('sequence_id')
    
    for seq_id, group in grouped:
        # Sort by sequence_counter
        group = group.sort_values('sequence_counter').reset_index(drop=True)
        
        # Apply feature engineering
        group_features = create_advanced_features(group)
        
        # Ensure all expected features exist
        for col in feature_cols:
            if col not in group_features.columns:
                group_features[col] = 0.0
        
        # Select features in the same order as training
        feature_data = group_features[feature_cols].values
        
        # Pad or truncate to sequence_length
        if len(feature_data) < sequence_length:
            padding = np.zeros((sequence_length - len(feature_data), feature_data.shape[1]))
            feature_data = np.vstack([feature_data, padding])
        else:
            feature_data = feature_data[:sequence_length]
        
        sequences.append(feature_data)
        sequence_ids.append(seq_id)
    
    X = np.array(sequences, dtype=np.float32)
    return X, sequence_ids


# Load model and artifacts if available
print("Attempting to load prediction model and artifacts...")
MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models') if '__file__' in globals() else 'models'
try:
    if not os.path.exists(os.path.join(MODEL_DIR, 'best_model.keras')):
        # fallback to final_model
        model_path = os.path.join(MODEL_DIR, 'final_model.keras')
    else:
        model_path = os.path.join(MODEL_DIR, 'best_model.keras')

    if os.path.exists(model_path):
        model = tf.keras.models.load_model(model_path)
        print(f"Loaded model from {model_path}")
    else:
        model = None
        print("No keras model found in models/ folder")

    label_encoder = None
    scaler = None
    feature_cols = None
    SEQUENCE_LENGTH = None

    le_path = os.path.join(MODEL_DIR, 'label_encoder.pkl')
    sc_path = os.path.join(MODEL_DIR, 'scaler.pkl')
    fc_path = os.path.join(MODEL_DIR, 'feature_cols.pkl')
    cfg_path = os.path.join(MODEL_DIR, 'config.pkl')

    if os.path.exists(le_path):
        with open(le_path, 'rb') as f:
            label_encoder = pickle.load(f)
    if os.path.exists(sc_path):
        with open(sc_path, 'rb') as f:
            scaler = pickle.load(f)
    if os.path.exists(fc_path):
        with open(fc_path, 'rb') as f:
            feature_cols = pickle.load(f)
    if os.path.exists(cfg_path):
        with open(cfg_path, 'rb') as f:
            config = pickle.load(f)
            SEQUENCE_LENGTH = config.get('sequence_length')

    print("Model artifacts load complete.")
    print(f"Model loaded: {model is not None}, label_encoder: {label_encoder is not None}, scaler: {scaler is not None}")
except Exception as e:
    print(f"Error loading model artifacts: {e}")

WINDOW_SIZE = [1280, 720]
VIDEO_SIZE = (16, 9)
DPI = 120
TOF_GRID_SIZE = (8, 8)
NUM_TOF_SENSORS = 5
NUM_THERMOPILE_SENSORS = 5

COLORS = {
    "background": [0.05, 0.05, 0.07],
    "background_top": [0.12, 0.12, 0.16],
    "mesh": "#e0e0e8",
    "text": "#ffffff",
    "text_secondary": "#e0e0e8",
    "text_tertiary": "#c0c0d0",
    "title_bg": "#1a1a2e",
    "figure_bg": "#0a0a12",
    "spine": "#4a4a6a",
}


def create_transform_matrix(rotation_matrix):
    """Create 4x4 transformation matrix from 3x3 rotation matrix."""
    transform_matrix = np.eye(4)
    transform_matrix[:3, :3] = rotation_matrix
    return transform_matrix


def extract_tof_data(row, sensor_num):
    """Extract ToF sensor data and reshape to 8x8 grid."""
    tof_data = []
    for i in range(64):
        column_name = f"tof_{sensor_num}_v{i}"
        if column_name in row.index:
            value = row[column_name]
            tof_data.append(np.nan if value == -1 else float(value))
        else:
            tof_data.append(np.nan)
    return np.array(tof_data).reshape(TOF_GRID_SIZE)


def load_data(csv_path, filters=None, use_cache=True):
    """Load and filter data with optional caching."""
    csv_path = pathlib.Path(csv_path)
    cache_dir = pathlib.Path(app.config['CACHE_FOLDER'])
    cache_file = cache_dir / f"{csv_path.stem}.parquet"

    if use_cache and cache_file.exists():
        print(f"Loading data from cache: {cache_file}")
        df = pd.read_parquet(cache_file)
    else:
        print(f"Loading data from {csv_path}...")
        df = pd.read_csv(csv_path)
        
        if use_cache:
            print(f"Creating cache file: {cache_file}")
            df.to_parquet(cache_file, index=False)

    # Apply filters
    if filters:
        for column, value in filters.items():
            if value:
                df = df[df[column] == value]
                if df.empty:
                    raise ValueError(f"No data found for {column} = {value}")

    unique_sequence_ids = df["sequence_id"].unique()
    if len(unique_sequence_ids) == 0:
        raise ValueError("No valid sequences found in the dataset")

    return df, unique_sequence_ids


def load_arm_mesh():
    """Load arm mesh from file."""
    # Allow overriding mesh path via config or environment
    mesh_path = app.config.get('ARM_MESH_PATH') or os.environ.get('ARM_MESH_PATH')
    default_mesh_path = r"D:\final_year_project\hand_visualizer_API\arm.obj"
    local_mesh_path = os.path.join(os.path.dirname(__file__), 'arm.obj')

    candidates = [mesh_path, default_mesh_path, local_mesh_path]
    for p in candidates:
        if not p:
            continue
        try:
            if os.path.exists(p):
                print(f"Loading arm mesh from: {p}")
                return pv.read(p)
        except Exception:
            continue

    # Fallback: build a simple procedural mesh (cylinder + sphere) so rendering can proceed
    print("Arm mesh not found in any candidate paths; using procedural fallback mesh.")
    try:
        cyl = pv.Cylinder(center=(0, 0, 0), direction=(0, 0, 1), radius=0.05, height=0.4)
        sph = pv.Sphere(radius=0.07, center=(0, 0, 0.2))
        # Append the two meshes into one
        mesh = cyl.merge(sph)
        return mesh
    except Exception as e:
        raise FileNotFoundError("Arm mesh not available and procedural fallback failed: " + str(e))


def check_ffmpeg():
    """Check if FFmpeg is available."""
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
        return True
    except (subprocess.SubprocessError, FileNotFoundError):
        return False


def prepare_sequence_data(df, sequence_id):
    """Prepare sequence data for rendering."""
    sequence_df = df[df["sequence_id"] == sequence_id].copy()
    sequence_df = sequence_df.sort_values(by=["sequence_counter"])

    sequence_data = []
    for _, row in sequence_df.iterrows():
        quat = [float(row[col]) for col in ["rot_w", "rot_x", "rot_y", "rot_z"]]
        acc = [float(row[col]) for col in ["acc_x", "acc_y", "acc_z"]]

        sequence_data.append(
            {
                "row": row,
                "sequence_counter": int(row["sequence_counter"]),
                "row_id": row["row_id"],
                "quat": quat,
                "acc": acc,
                "gesture": row["gesture"],
                "behavior": row["behavior"],
                "orientation": row["orientation"],
                "phase": row["phase"],
                "sequence_type": row["sequence_type"],
            }
        )

    return sequence_data, sequence_df["gesture"].iloc[0]


def setup_plotter():
    """Setup PyVista plotter with consistent lighting and camera."""
    try:
        plotter = pv.Plotter(notebook=False, off_screen=True, window_size=WINDOW_SIZE)
    except Exception as e:
        print(f"PyVista plotter creation failed (falling back): {e}")
        return None
    plotter.set_background(COLORS["background"], top=COLORS["background_top"])
    plotter.add_axes(interactive=True, line_width=2)
    plotter.camera_position = "yz"
    plotter.camera.up = [0, -1, 0]

    plotter.remove_all_lights()
    light_configs = [
        {"position": (0, 10, 10), "color": [1, 1, 1], "intensity": 0.7},
        {"position": (10, -5, 0), "color": [0.9, 0.9, 1], "intensity": 0.5},
        {"position": (-10, -10, -10), "color": [0.7, 0.7, 0.8], "intensity": 0.3},
    ]

    for config in light_configs:
        light = pv.Light(
            position=config["position"],
            focal_point=(0, 0, 0),
            color=config["color"],
            intensity=config["intensity"],
        )
        plotter.add_light(light)

    return plotter


def create_sensor_subplot(fig, frame_data, sensor_num, subplot_pos):
    """Create a single ToF sensor visualization."""
    ax = plt.subplot(subplot_pos)
    ax.set_facecolor(COLORS["figure_bg"])

    tof_data = extract_tof_data(frame_data["row"], sensor_num)
    ax.imshow(tof_data, cmap=plt.cm.plasma, vmin=0, vmax=254, interpolation="bilinear")
    ax.set_title(
        f"ToF {sensor_num}",
        fontsize=10,
        color=COLORS["text_secondary"],
        fontweight="medium",
    )
    ax.set_xticks([])
    ax.set_yticks([])

    for spine in ax.spines.values():
        spine.set_edgecolor(COLORS["spine"])
        spine.set_linewidth(0.8)


def create_thermopile_subplot(fig, frame_data, subplot_pos):
    """Create thermopile sensor visualization."""
    ax = plt.subplot(subplot_pos)
    ax.set_facecolor(COLORS["figure_bg"])

    therm_data = []
    for j in range(1, NUM_THERMOPILE_SENSORS + 1):
        col_name = f"thm_{j}"
        if col_name in frame_data["row"].index:
            therm_data.append(float(frame_data["row"][col_name]))
        else:
            therm_data.append(np.nan)

    y_pos = np.arange(NUM_THERMOPILE_SENSORS)
    temp_min, temp_max = 20, 40
    normalized_temps = [
        (temp - temp_min) / (temp_max - temp_min) if not np.isnan(temp) else 0.5
        for temp in therm_data
    ]

    colors = plt.cm.magma([max(0, min(1, norm_temp)) for norm_temp in normalized_temps])
    ax.barh(y_pos, therm_data, color=colors, height=0.7, edgecolor="none")
    ax.set_xlim(20, 40)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(
        [f"{j + 1}" for j in range(NUM_THERMOPILE_SENSORS)],
        fontsize=10,
        color=COLORS["text_secondary"],
    )
    ax.set_title(
        "Thermopile", fontsize=10, color=COLORS["text_secondary"], fontweight="medium"
    )
    ax.set_xlabel("°C", fontsize=10, color=COLORS["text_tertiary"])
    ax.tick_params(
        axis="both", which="major", labelsize=9, colors=COLORS["text_tertiary"]
    )
    ax.grid(axis="x", linestyle="--", alpha=0.15, color=COLORS["text_tertiary"])

    for spine in ax.spines.values():
        spine.set_edgecolor(COLORS["spine"])
        spine.set_linewidth(0.8)


def create_frame_info_text(frame_data):
    """Generate frame information text."""
    return (
        f"Subject: {frame_data['row']['subject']} | "
        f"Gesture: {frame_data['gesture']} | "
        f"Orientation: {frame_data['orientation']} | "
        f"Phase: {frame_data['phase']} | "
        f"Counter: {frame_data['sequence_counter']}"
    )


def render_frame_with_sensors(plotter, mesh, original_points, frame_data, frame_index, temp_dir):
    """Render a single frame with sensor data."""
    mesh.points = original_points.copy()
    rot = R.from_quat(frame_data["quat"], scalar_first=True)
    transform = create_transform_matrix(rot.as_matrix())
    mesh.transform(transform, inplace=True)

    pv_img = None
    if plotter is not None:
        try:
            plotter.clear_actors()
            plotter.add_mesh(
                mesh,
                color=COLORS["mesh"],
                specular=0.3,
                specular_power=5,
                ambient=0.5,
                diffuse=0.6,
                smooth_shading=False,
            )
            pv_img = plotter.screenshot(return_img=True)
        except Exception as e:
            print(f"Warning: PyVista rendering failed for frame {frame_index}: {e}")
            pv_img = None

    # If PyVista failed or not available, create a simple placeholder image
    if pv_img is None:
        try:
            h, w = 720, 1280
            bg = np.array(COLORS["figure_bg"])
            pv_img = (np.ones((h, w, 3), dtype=np.float32) * bg).astype(np.float32)
            # add simple overlay text (using matplotlib) will be done when composing final figure
        except Exception:
            pv_img = np.zeros((720, 1280, 3), dtype=np.uint8)

    fig = plt.figure(figsize=VIDEO_SIZE, dpi=DPI, facecolor=COLORS["figure_bg"])
    gs = plt.GridSpec(2, 1, height_ratios=[2, 1], figure=fig)

    ax_3d = plt.subplot(gs[0])
    ax_3d.imshow(pv_img)
    ax_3d.set_xticks([])
    ax_3d.set_yticks([])
    ax_3d.axis("off")
    ax_3d.set_title(
        create_frame_info_text(frame_data),
        fontsize=11,
        color=COLORS["text"],
        backgroundcolor=COLORS["title_bg"],
        pad=10,
        fontweight="medium",
    )

    gs_sensors = plt.GridSpec(1, 6, wspace=0.3, figure=fig)
    gs_sensors.update(top=0.45, bottom=0.05, left=0.05, right=0.95)

    for j in range(NUM_TOF_SENSORS):
        create_sensor_subplot(fig, frame_data, j + 1, gs_sensors[0, j])

    create_thermopile_subplot(fig, frame_data, gs_sensors[0, 5])

    frame_file = os.path.join(temp_dir, f"frame_{frame_index:05d}.png")
    plt.savefig(
        frame_file,
        facecolor=COLORS["figure_bg"],
        bbox_inches="tight",
        pad_inches=0.1,
        dpi=DPI,
    )
    plt.close(fig)
    return frame_file


def create_video_from_frames(frame_files, output_file, framerate, temp_dir):
    """Combine frames into video using FFmpeg."""
    output_file = os.path.abspath(output_file)
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(framerate),
        "-i",
        os.path.join(temp_dir, "frame_%05d.png"),
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-vf",
        "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1:1",
        output_file,
    ]

    subprocess.run(ffmpeg_cmd, check=True)
    
    # Verify the video was created
    if not os.path.exists(output_file):
        raise FileNotFoundError(f"FFmpeg did not create output file: {output_file}")
    
    # Cleanup frames
    for file in frame_files:
        if os.path.exists(file):
            os.remove(file)
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)


def render_animation(sequence_data, output_file, framerate=10):
    """Main rendering function with sensor visualizations."""
    mesh = load_arm_mesh()
    original_points = mesh.points.copy()
    temp_dir = tempfile.mkdtemp()

    plotter = setup_plotter()
    frame_files = []

    for i, frame_data in enumerate(sequence_data):
        frame_file = render_frame_with_sensors(
            plotter, mesh, original_points, frame_data, i, temp_dir
        )
        frame_files.append(frame_file)

    if plotter is not None:
        try:
            plotter.close()
        except Exception:
            pass
    create_video_from_frames(frame_files, output_file, framerate, temp_dir)


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    ffmpeg_available = check_ffmpeg()
    return jsonify({
        'status': 'healthy',
        'ffmpeg_available': ffmpeg_available
    })


@app.route('/predict', methods=['POST'])
def predict_compat():
    """Compatibility endpoint for legacy frontend expecting /predict.

    This server currently exposes rendering and sequence endpoints. The
    original prediction logic (model loading and inference) was not
    included here. To avoid 404s from the frontend, return a clear JSON
    response explaining the situation.
    """
    # If model artifacts loaded, perform real prediction
    print("/predict called")
    if model is None or label_encoder is None or scaler is None or feature_cols is None or SEQUENCE_LENGTH is None:
        return jsonify({
            'success': False,
            'error': 'Prediction artifacts not available on server. See server logs.'
        }), 500

    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        file = request.files['file']
        if file.filename == '' or not file.filename.endswith('.csv'):
            return jsonify({'error': 'Invalid CSV file'}), 400

        test_df = pd.read_csv(file)
        X_test, seq_ids = prepare_test_sequences(test_df, SEQUENCE_LENGTH, feature_cols)

        # Normalize features
        X_test_flat = X_test.reshape(-1, X_test.shape[-1])
        X_test_flat_scaled = scaler.transform(X_test_flat)
        X_test_scaled = X_test_flat_scaled.reshape(X_test.shape)

        # Predict
        predictions_proba = model.predict(X_test_scaled, verbose=0)
        predictions = np.argmax(predictions_proba, axis=1)
        predicted_labels = label_encoder.inverse_transform(predictions)
        confidence_scores = np.max(predictions_proba, axis=1)

        results = []
        for i, seq_id in enumerate(seq_ids):
            results.append({
                'sequence_id': seq_id,
                'predicted_gesture': str(predicted_labels[i]),
                'confidence': float(confidence_scores[i]),
                'probabilities': {
                    str(label_encoder.classes_[j]): float(predictions_proba[i][j])
                    for j in range(len(label_encoder.classes_))
                }
            })

        return jsonify({
            'success': True,
            'num_sequences': len(results),
            'predictions': results,
            'summary': {
                'total_sequences': len(results),
                'gesture_distribution': pd.Series(predicted_labels).value_counts().to_dict(),
                'average_confidence': float(np.mean(confidence_scores))
            }
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/predict_batch', methods=['POST'])
def predict_batch_compat():
    """Batch prediction endpoint (compat) - saves predictions CSV if artifacts available."""
    print("/predict_batch called")
    if model is None or label_encoder is None or scaler is None or feature_cols is None or SEQUENCE_LENGTH is None:
        return jsonify({
            'success': False,
            'error': 'Prediction artifacts not available on server. See server logs.'
        }), 500

    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        file = request.files['file']
        if file.filename == '' or not file.filename.endswith('.csv'):
            return jsonify({'error': 'Invalid CSV file'}), 400

        test_df = pd.read_csv(file)
        X_test, seq_ids = prepare_test_sequences(test_df, SEQUENCE_LENGTH, feature_cols)

        # Normalize features
        X_test_flat = X_test.reshape(-1, X_test.shape[-1])
        X_test_flat_scaled = scaler.transform(X_test_flat)
        X_test_scaled = X_test_flat_scaled.reshape(X_test.shape)

        # Predict
        predictions_proba = model.predict(X_test_scaled, verbose=0)
        predictions = np.argmax(predictions_proba, axis=1)
        predicted_labels = label_encoder.inverse_transform(predictions)

        submission = pd.DataFrame({
            'sequence_id': seq_ids,
            'gesture': predicted_labels
        })

        output_filename = f"predictions_{int(time.time())}.csv"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        submission.to_csv(output_path, index=False)

        return jsonify({
            'success': True,
            'message': f'Predictions saved to {output_filename}',
            'num_sequences': len(submission),
            'sample_predictions': submission.head(10).to_dict(orient='records')
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/render', methods=['POST'])
def render_video():
    """
    Render video from CSV data.
    
    Form Parameters:
    - file: CSV file (required)
    - subject: Subject ID filter (optional)
    - gesture: Gesture filter (optional)
    - behavior: Behavior filter (optional)
    - phase: Phase filter (optional)
    - orientation: Orientation filter (optional)
    - framerate: Video framerate (optional, default: 10)
    - sequence_index: Sequence index to render (optional, default: 0)
    - use_cache: Use parquet caching (optional, default: true)
    """
    try:
        # Check FFmpeg availability
        if not check_ffmpeg():
            return jsonify({
                'error': 'FFmpeg is not available on the server'
            }), 500

        # Validate file upload
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'Empty filename'}), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'File must be a CSV'}), 400

        # Save uploaded file
        unique_id = str(uuid.uuid4())
        filename = secure_filename(file.filename)
        csv_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{unique_id}_{filename}")
        file.save(csv_path)

        # Get parameters
        filters = {
            'subject': request.form.get('subject'),
            'gesture': request.form.get('gesture'),
            'behavior': request.form.get('behavior'),
            'phase': request.form.get('phase'),
            'orientation': request.form.get('orientation')
        }
        
        framerate = int(request.form.get('framerate', 10))
        sequence_index = int(request.form.get('sequence_index', 0))
        use_cache = request.form.get('use_cache', 'true').lower() == 'true'

        # Load and filter data
        df, unique_sequence_ids = load_data(csv_path, filters, use_cache)

        if sequence_index >= len(unique_sequence_ids):
            sequence_index = 0
        
        selected_sequence_id = unique_sequence_ids[sequence_index]
        sequence_data, gesture_name = prepare_sequence_data(df, selected_sequence_id)

        # Generate output filename
        subject = filters['subject'] or df.loc[df['sequence_id'] == selected_sequence_id, 'subject'].iloc[0]
        safe_gesture_name = gesture_name.replace(" - ", "_").replace(" ", "_")
        output_filename = f"{subject}_{safe_gesture_name}_{selected_sequence_id}_{unique_id}.mp4"
        output_path = os.path.abspath(os.path.join(app.config['OUTPUT_FOLDER'], output_filename))
        print(f"Starting render for sequence {selected_sequence_id}")
        print(f"Output path: {output_path}")
        
        render_animation(sequence_data, output_path, framerate)
        
        print(f"Render completed: {output_path}")

        if os.path.exists(csv_path):
            os.remove(csv_path)

        if not os.path.exists(output_path):
            raise FileNotFoundError(f"Video file was not created: {output_path}")

        return send_file(
            output_path,
            mimetype='video/mp4',
            as_attachment=True,
            download_name=output_filename
        )

    except Exception as e:
        print(f"ERROR in render_video: {str(e)}")  # Add this
        import traceback
        traceback.print_exc()
        # Cleanup on error
        if 'csv_path' in locals() and os.path.exists(csv_path):
            os.remove(csv_path)
        
        return jsonify({
            'error': str(e)
        }), 500



@app.route('/sequences', methods=['POST'])
def get_sequences():
    """
    Get available sequences from CSV file.
    
    Form Parameters:
    - file: CSV file (required)
    - subject: Subject ID filter (optional)
    - gesture: Gesture filter (optional)
    - behavior: Behavior filter (optional)
    - phase: Phase filter (optional)
    - orientation: Orientation filter (optional)
    """
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '' or not file.filename.endswith('.csv'):
            return jsonify({'error': 'Invalid CSV file'}), 400

        # Save uploaded file temporarily
        unique_id = str(uuid.uuid4())
        filename = secure_filename(file.filename)
        csv_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{unique_id}_{filename}")
        file.save(csv_path)

        # Get filters
        filters = {
            'subject': request.form.get('subject'),
            'gesture': request.form.get('gesture'),
            'behavior': request.form.get('behavior'),
            'phase': request.form.get('phase'),
            'orientation': request.form.get('orientation')
        }

        # Load data
        df, unique_sequence_ids = load_data(csv_path, filters, use_cache=True)

        # Get sequence info
        sequences = []
        for seq_id in unique_sequence_ids:
            seq_df = df[df['sequence_id'] == seq_id]
            sequences.append({
                'sequence_id': seq_id,
                'subject': seq_df['subject'].iloc[0],
                'gesture': seq_df['gesture'].iloc[0],
                'behavior': seq_df['behavior'].iloc[0],
                'orientation': seq_df['orientation'].iloc[0],
                'phase': seq_df['phase'].iloc[0],
                'frame_count': len(seq_df)
            })

        # Cleanup
        if os.path.exists(csv_path):
            os.remove(csv_path)

        return jsonify({
            'total_sequences': len(sequences),
            'sequences': sequences
        })

    except Exception as e:
        if 'csv_path' in locals() and os.path.exists(csv_path):
            os.remove(csv_path)
        
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)