import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras import backend as K
from tensorflow.keras import layers, Model, callbacks
from scipy.spatial.transform import Rotation as R
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
import pickle
import os
import warnings
warnings.filterwarnings('ignore')

# Set seeds for reproducibility
np.random.seed(42)
tf.random.set_seed(42)

# ==================== FEATURE ENGINEERING ====================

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

# ==================== DATA PREPROCESSING ====================

def prepare_sequences(df, sequence_length=128, is_train=True):
    """Prepare sequences from dataframe"""
    sequences = []
    labels = []
    sequence_ids = []
    
    # Group by sequence_id
    grouped = df.groupby('sequence_id')
    
    for seq_id, group in grouped:
        # Sort by sequence_counter
        group = group.sort_values('sequence_counter').reset_index(drop=True)
        
        # Apply feature engineering
        group_features = create_advanced_features(group)
        
        # Select feature columns (exclude metadata and raw ToF pixels)
        exclude_cols = ['row_id', 'sequence_id', 'sequence_counter', 'subject']
        if is_train:
            exclude_cols.extend(['sequence_type', 'orientation', 'behavior', 'phase', 'gesture'])
        
        # Exclude raw ToF pixel columns
        tof_pixel_cols = [f"tof_{i}_v{p}" for i in range(1, 6) for p in range(64)]
        exclude_cols.extend(tof_pixel_cols)
        
        feature_cols = [col for col in group_features.columns if col not in exclude_cols]
        feature_data = group_features[feature_cols].values
        
        # Pad or truncate to sequence_length
        if len(feature_data) < sequence_length:
            # Pad with zeros
            padding = np.zeros((sequence_length - len(feature_data), feature_data.shape[1]))
            feature_data = np.vstack([feature_data, padding])
        else:
            # Truncate
            feature_data = feature_data[:sequence_length]
        
        sequences.append(feature_data)
        sequence_ids.append(seq_id)
        
        if is_train:
            # Use the most common gesture in the sequence as label
            label = group['gesture'].mode()[0] if len(group['gesture'].mode()) > 0 else group['gesture'].iloc[0]
            labels.append(label)
    
    X = np.array(sequences, dtype=np.float32)
    
    if is_train:
        return X, labels, sequence_ids, feature_cols
    else:
        return X, sequence_ids, feature_cols

# ==================== MODEL ARCHITECTURE ====================

def conv_block(x, filters, kernel_size, name):
    """Convolutional block with batch norm and dropout"""
    x = layers.Conv1D(filters, kernel_size, padding='same', name=f"{name}_conv")(x)
    x = layers.BatchNormalization(name=f"{name}_bn")(x)
    x = layers.Activation('relu', name=f"{name}_relu")(x)
    x = layers.Dropout(0.3, name=f"{name}_drop")(x)
    return x

def attention_block(x, name="attention"):
    """
    Keras-friendly attention block using MultiHeadAttention.
    Keeps everything symbolic (no raw tf.matmul on KerasTensors).
    """
    # get static hidden dim (int) safely
    hidden = K.int_shape(x)[-1]
    if hidden is None:
        # fallback in case shape is dynamic; choose sensible defaults
        num_heads = 4
        key_dim = 32
    else:
        num_heads = 4
        key_dim = max(1, hidden // num_heads)

    # Multi-head self-attention (queries=keys=values = x)
    attn = layers.MultiHeadAttention(
        num_heads=num_heads,
        key_dim=key_dim,
        dropout=0.1,
        name=name
    )(x, x)

    # Residual connection + layer norm
    out = layers.Add()([x, attn])
    out = layers.LayerNormalization(name=f"{name}_ln")(out)
    return out
def build_improved_model(input_len=128, num_features=84, num_classes=18):
    """Build improved deep learning model for gesture recognition"""
    inp = layers.Input(shape=(input_len, num_features), name="input")
    
    # Initial feature extraction with multiple scales
    x1 = conv_block(inp, 64, 3, "c1_a")
    x2 = conv_block(inp, 64, 5, "c1_b")
    x3 = conv_block(inp, 64, 7, "c1_c")
    x = layers.Concatenate(name="concat_initial")([x1, x2, x3])
    
    # Deeper convolutional layers
    x = conv_block(x, 128, 3, "c2")
    x = conv_block(x, 128, 3, "c3")
    x = layers.MaxPooling1D(pool_size=2, name="pool1")(x)
    
    x = conv_block(x, 256, 3, "c4")
    x = conv_block(x, 256, 3, "c5")
    x = layers.MaxPooling1D(pool_size=2, name="pool2")(x)
    
    # Bidirectional LSTM layers
    # Note: recurrent_dropout might be slow on GPU; it's ok but if you see warnings you can remove it.
    x = layers.Bidirectional(
        layers.LSTM(128, return_sequences=True, dropout=0.3, recurrent_dropout=0.2),
        name="bilstm1"
    )(x)
    x = layers.Bidirectional(
        layers.LSTM(64, return_sequences=True, dropout=0.3, recurrent_dropout=0.2),
        name="bilstm2"
    )(x)
    
    # Attention mechanism (replaced with Keras-friendly block)
    x = attention_block(x, name="attention")
    
    # Global pooling
    gap = layers.GlobalAveragePooling1D(name="gap")(x)
    gmp = layers.GlobalMaxPooling1D(name="gmp")(x)
    x = layers.Concatenate(name="pool_concat")([gap, gmp])
    
    # Dense layers
    x = layers.Dense(256, activation='relu', name="dense1")(x)
    x = layers.BatchNormalization(name="bn_dense1")(x)
    x = layers.Dropout(0.5, name="drop_dense1")(x)
    
    x = layers.Dense(128, activation='relu', name="dense2")(x)
    x = layers.BatchNormalization(name="bn_dense2")(x)
    x = layers.Dropout(0.5, name="drop_dense2")(x)
    
    # Output layer
    out = layers.Dense(num_classes, activation='softmax', name="output")(x)
    
    model = Model(inputs=inp, outputs=out, name="gesture_recognition_model")
    
    # Compile with optimizer and metrics
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-4),
        loss='sparse_categorical_crossentropy',
        metrics=['sparse_categorical_accuracy']
    )
    
    return model

# ==================== MAIN TRAINING ====================

def main():
    print("=" * 60)
    print("SMARTWATCH GESTURE RECOGNITION - MODEL TRAINING")
    print("=" * 60)
    
    # Load training data
    print("\n[1/7] Loading training data...")
    train_df = pd.read_csv(r"D:\final_year_project\cmi-detect-behavior-with-sensor-data\train.csv")
    print(f"Loaded {len(train_df)} rows from training data")
    print(f"Unique sequences: {train_df['sequence_id'].nunique()}")
    print(f"Unique gestures: {train_df['gesture'].nunique()}")
    
    # Prepare sequences
    print("\n[2/7] Preparing sequences with feature engineering...")
    SEQUENCE_LENGTH = 128
    X, y_labels, seq_ids, feature_cols = prepare_sequences(train_df, SEQUENCE_LENGTH, is_train=True)
    print(f"Prepared {len(X)} sequences")
    print(f"Sequence shape: {X.shape}")
    print(f"Number of features: {X.shape[2]}")
    
    # Encode labels
    print("\n[3/7] Encoding labels...")
    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(y_labels)
    num_classes = len(label_encoder.classes_)
    print(f"Number of classes: {num_classes}")
    print(f"Classes: {label_encoder.classes_}")
    
    # Normalize features
    print("\n[4/7] Normalizing features...")
    X_flat = X.reshape(-1, X.shape[-1])
    scaler = StandardScaler()
    X_flat_scaled = scaler.fit_transform(X_flat)
    X_scaled = X_flat_scaled.reshape(X.shape)
    
    # Split data
    print("\n[5/7] Splitting data into train/validation...")
    X_train, X_val, y_train, y_val = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"Training samples: {len(X_train)}")
    print(f"Validation samples: {len(X_val)}")
    
    # Build model
    print("\n[6/7] Building model...")
    model = build_improved_model(
        input_len=SEQUENCE_LENGTH,
        num_features=X.shape[2],
        num_classes=num_classes
    )
    print(model.summary())
    
    # Callbacks
    os.makedirs('models', exist_ok=True)
    checkpoint = callbacks.ModelCheckpoint(
        'models/best_model.keras',
        monitor='val_sparse_categorical_accuracy',
        save_best_only=True,
        mode='max',
        verbose=1
    )
    early_stop = callbacks.EarlyStopping(
        monitor='val_sparse_categorical_accuracy',
        patience=15,
        restore_best_weights=True,
        verbose=1
    )
    reduce_lr = callbacks.ReduceLROnPlateau(
        monitor='val_loss',
        factor=0.5,
        patience=5,
        min_lr=1e-7,
        verbose=1
    )
    
    # Train model
    print("\n[7/7] Training model...")
    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=100,
        batch_size=32,
        callbacks=[checkpoint, early_stop, reduce_lr],
        verbose=1
    )
    
    # Save artifacts
    print("\n" + "=" * 60)
    print("Saving model artifacts...")
    model.save('models/final_model.keras')
    
    with open('models/label_encoder.pkl', 'wb') as f:
        pickle.dump(label_encoder, f)
    
    with open('models/scaler.pkl', 'wb') as f:
        pickle.dump(scaler, f)
    
    with open('models/feature_cols.pkl', 'wb') as f:
        pickle.dump(feature_cols, f)
    
    config = {
        'sequence_length': SEQUENCE_LENGTH,
        'num_features': X.shape[2],
        'num_classes': num_classes
    }
    with open('models/config.pkl', 'wb') as f:
        pickle.dump(config, f)
    
    # Final evaluation
    print("\n" + "=" * 60)
    print("TRAINING COMPLETE!")
    print("=" * 60)
    val_loss, val_acc = model.evaluate(X_val, y_val, verbose=0)
    print(f"\nFinal Validation Accuracy: {val_acc*100:.2f}%")
    print(f"Final Validation Loss: {val_loss:.4f}")
    print(f"\nModel saved to: models/final_model.keras")
    print(f"Best model saved to: models/best_model.keras")
    print("=" * 60)

if __name__ == "__main__":
    main()