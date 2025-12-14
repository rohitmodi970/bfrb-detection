# BFRB Detection System

A comprehensive web application for detecting and visualizing Body-Focused Repetitive Behaviors (BFRBs) using smartwatch sensor data. This system combines machine learning model inference with 3D gesture visualization to help identify behaviors such as hair pulling (trichotillomania), skin picking (dermatillomania), nail biting, and face touching.

## Project Overview

This application processes IMU (accelerometer, gyroscope, quaternion) and thermal sensor data from smartwatch CSV files to:
- **Predict BFRB patterns** using a trained TensorFlow/Keras neural network
- **Visualize 3D hand movements** from quaternion data as animated videos
- **Provide confidence-adjusted insights** for specific location-gesture-posture combinations
- **Generate detailed behavior reports** with gesture distribution analytics

## Team Structure

The project is developed by a team of five members, with each member having clearly defined roles and responsibilities to ensure effective collaboration.

- **Rohit Kumar Modi** - Team Leader and Full Stack Developer  
  Responsible for overall project planning, coordination among team members, task distribution, and monitoring progress. Ensures timely completion of milestones.

- **Rohit Sharma** - Machine Learning and Deep Learning Developer  
  Handles model selection, training, optimization, and evaluation. Responsible for implementing machine learning and deep learning algorithms for behavior detection.

- **Rishu Raj** - Web Developer and Research  
  Responsible for researching existing methods, studying related work, and developing a web interface for project demonstration and visualization of results.

- **Ritika Shaw** - Project Report and Research  
  Handles documentation, report writing, formatting, and research support. Ensures clarity and correctness of the project report.

- **Rudraksh Jaiswal** - Presentation Developer  
  Responsible for creating project presentations, slides, diagrams, and visual explanations for reviews and final submission.

All team members work collaboratively and support each other when required.

## Tech Stack

### Frontend
- **Next.js** - React framework with App Router
- **TypeScript** - Type-safe development
- **Tailwind CSS** - Utility-first styling
- **shadcn/ui** - Accessible component library
- **Lucide React** - Icon library

### Backend
- **Python 3.x** - Core runtime
- **Flask** - Web framework and REST API
- **TensorFlow/Keras** - Neural network inference
- **PyVista/VTK** - 3D rendering and visualization
- **Matplotlib** - Data visualization
- **FFmpeg** - Video encoding
- **pandas/numpy** - Data processing
- **SciPy** - Quaternion and rotation calculations

### Development Tools
- **pnpm** - Fast, disk-efficient package manager
- **Turbo** - High-performance build system for monorepos
- **ESLint** - Code linting
- **PostCSS** - CSS transformations

### ML/Data Pipeline
- **Keras (.keras format)** - Model artifacts
- **Scikit-learn** - Label encoding, scaling, feature extraction
- **Advanced features** - Gravity removal, angular velocity, custom time-series features

## Project Structure

```
bfrb/
├── apps/
│   ├── backend/          # Flask API server
│   │   ├── app.py       # Main API endpoints (/predict, /sequences, /render)
│   │   ├── model.py     # Model loading and inference
│   │   └── models/      # Trained model artifacts
│   └── web/             # Next.js frontend
│       ├── app/         # App Router pages
│       │   ├── page.tsx         # Home page
│       │   ├── predict/         # Prediction interface
│       │   └── gesture/         # Gesture visualizer
│       └── components/  # React components
├── packages/
│   ├── ui/              # Shared UI components
│   ├── eslint-config/   # Shared ESLint configs
│   └── typescript-config/ # Shared TypeScript configs
└── pnpm-workspace.yaml  # Monorepo configuration
```

## Getting Started

### Prerequisites
- Node.js 18+ and pnpm
- Python 3.8+
- FFmpeg (for video rendering)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd bfrb
```

2. Install frontend dependencies:
```bash
pnpm install
```

3. Install backend dependencies:
```bash
pip install flask flask-cors tensorflow pandas numpy scipy pyvista matplotlib
```

### Running the Application

1. **Start the backend server:**
```powershell
# From project root
cd apps/backend
$env:FLASK_APP = "app.py"
flask run --port 5000
```

2. **Start the frontend development server:**
```powershell
# From project root
pnpm --filter ./apps/web dev
```

3. Open [http://localhost:3000](http://localhost:3000) in your browser.

## Features

### 1. Prediction Tool (`/predict`)
- Upload smartwatch sensor CSV files
- Run ML inference to detect BFRB patterns
- View detailed predictions with confidence scores
- See behavior distribution and summary statistics
- Adjusted confidence scoring for specific gesture combinations

### 2. Gesture Visualizer (`/predict`)
- Upload CSV data with quaternion orientation
- Filter sequences by subject, gesture, behavior, phase
- Render 3D hand movement videos from sensor data
- Adjustable framerate and render settings
- Cache support for faster re-rendering

### 3. BFRB Quick Check
- Location-gesture-posture combination analyzer
- Confidence adjustment for specific behaviors (e.g., cheek pinching)
- Real-time matching against prediction results

## API Endpoints

### Backend (Flask - Port 5000)

- `POST /predict` - Run ML inference on uploaded CSV
  - Input: FormData with `file` (CSV)
  - Output: `{ success, num_sequences, predictions[], summary }`

- `POST /sequences` - Extract sequences from CSV with filters
  - Input: FormData with `file` and optional filters
  - Output: `{ sequences[], total_sequences }`

- `POST /render` - Generate 3D video from quaternion data
  - Input: FormData with `file`, `sequence_index`, `framerate`
  - Output: Video blob (MP4)

- `GET /health` - Health check endpoint

## Development

### Adding UI Components

To add shadcn/ui components to your app:

```bash
pnpm dlx shadcn@latest add button -c apps/web
```

This places components in `packages/ui/src/components`.

### Using Shared Components

Import components from the `ui` package:

```tsx
import { Button } from "@workspace/ui/components/button"
```

### Environment Variables

Create `.env.local` in `apps/web/`:
```env
NEXT_PUBLIC_API_URL=http://localhost:5000
```

## Model Details

### Dataset
- **Test Set Size:** 143,737 gesture sequences
- **Sampling Rate:** 20Hz
- **Sequence Length:** 128 timesteps (~6.4 seconds)
- **Number of Classes:** 18 distinct gestures
- **Sensors:** 
  - 9-axis IMU (accelerometer, gyroscope, magnetometer)
  - 5× Time-of-Flight arrays (8×8 pixels each)
  - 5× Thermal sensors

### Architecture Overview
The system employs a **Hybrid Deep Learning Model** combining CNNs, Bidirectional LSTMs, and Attention mechanisms for temporal gesture recognition.

**Model Pipeline:**
1. **Feature Engineering Layer**
2. **Multi-Scale Convolutional Feature Extraction**
3. **Bidirectional LSTM for Temporal Modeling**
4. **Multi-Head Attention Mechanism**
5. **Dense Classification Layers**

### Input Features
- **Raw IMU Data:** 
  - Accelerometer (ax, ay, az)
  - Quaternion orientation (qw, qx, qy, qz)
  - Gyroscope-derived angular velocity
- **Time-of-Flight (ToF) Sensors:** 5 sensors × 8×8 pixel grid (64 values each)
- **Thermal Sensors:** 5 thermal readings
- **Sequence Length:** 128 timesteps at 20 Hz sampling rate

### Advanced Feature Engineering
The model creates 80+ engineered features including:

**Physics-Based Features:**
- **Gravity Removal:** Linear acceleration computed using quaternion-based rotation matrices
- **Angular Distance:** Frame-to-frame rotation angles using SciPy's Rotation class
- **Angular Velocity:** Derived from quaternion differentials (ω = Δq/Δt)
- **Jerk Signals:** First derivatives of linear acceleration magnitude

**Statistical Features:**
- Skewness and Kurtosis for motion patterns
- Rolling means and standard deviations
- Min, max, median, range for each sensor

**Spatial Features (ToF):**
- Center vs. edge pixel aggregations (8×8 grid analysis)
- Cross-sensor variance and correlations
- Thermal gradient features

### Deep Learning Architecture

**Layer Stack:**
```
Input (128 timesteps × 84 features)
  ↓
Multi-Scale Conv1D [kernel=3,5,7] → 64 filters each → Concatenate
  ↓
Conv1D (128 filters) + BatchNorm + Dropout(0.3)
Conv1D (128 filters) + MaxPool(2)
  ↓
Conv1D (256 filters) × 2 + MaxPool(2)
  ↓
Bidirectional LSTM (128 units, recurrent_dropout=0.2) × 2
  ↓
Multi-Head Attention (4 heads, key_dim=32)
  ↓
LayerNormalization + Residual Connection
  ↓
GlobalMaxPooling1D
  ↓
Dense(256) → ReLU → Dropout(0.5)
Dense(128) → ReLU → Dropout(0.4)
  ↓
Dense(18 classes) → Softmax
```

**Total Parameters:** ~2.5M trainable parameters

### Model Performance
Based on comparative analysis (see `model_summary.csv`):

| Model | Accuracy | Train Time (s) | Inference Time (s) |
|-------|----------|----------------|-------------------|
| **Attention + BiLSTM** | **76.8%** | 18,732 | 0.32 |
| KNN | 84.0% | 0.49 | 752.64 |
| XGBoost | 43.6% | 182.39 | 1.22 |
| Random Forest | 40.0% | 351 | 1.1 |
| SVC (RBF) | 32.8% | 7,030 | 5.0 |
| Logistic Regression | 32.0% | 121.5 | 0.8 |
| Decision Tree | 28.0% | 8 | 0.4 |
| Naive Bayes | 22.1% | 1.10 | 3.75 |

**Note:** While KNN shows higher validation accuracy, the Attention-BiLSTM model is deployed due to superior inference speed (0.32s vs 752s) and better generalization on unseen sequences.

### Python Libraries for Model

**Core ML/DL:**
- **TensorFlow 2.x** - Deep learning framework
  - `tensorflow.keras` - High-level neural network API
  - `keras.layers` - Conv1D, LSTM, Bidirectional, MultiHeadAttention, BatchNormalization, Dropout
  - `keras.callbacks` - EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
  - `keras.backend` - Low-level tensor operations

**Scientific Computing:**
- **NumPy** - Array operations and numerical computing
- **pandas** - Data manipulation and CSV processing
- **SciPy** - Advanced mathematics
  - `scipy.spatial.transform.Rotation` - Quaternion to rotation matrix conversions
  - Used for gravity removal and angular calculations

**Machine Learning:**
- **scikit-learn** - Preprocessing and utilities
  - `LabelEncoder` - Gesture label encoding to integer classes
  - `StandardScaler` - Feature normalization (zero mean, unit variance)
  - `train_test_split` - Dataset splitting

**Data Processing:**
- **pickle** - Model artifact serialization (scaler, encoder, feature columns)
- **warnings** - Suppress TensorFlow/NumPy runtime warnings

### Training Configuration
- **Optimizer:** Adam (learning rate: 0.001)
- **Loss Function:** Sparse Categorical Crossentropy
- **Batch Size:** 32
- **Epochs:** 100 (with early stopping, patience=15)
- **Learning Rate Schedule:** ReduceLROnPlateau (factor=0.5, patience=5)
- **Regularization:** Dropout (0.2-0.5), L2 weight decay, Batch Normalization
- **Data Augmentation:** Sequence-level time warping and noise injection

### Model Artifacts
The deployed model includes:
- `best_model.keras` or `final_model.keras` - Trained model weights
- `label_encoder.pkl` - Gesture name ↔ class ID mapping
- `scaler.pkl` - Feature normalization parameters
- `feature_cols.pkl` - List of 84 feature column names
- `config.pkl` - Model configuration metadata

## License

[Add your license here]

## Acknowledgments

[Add acknowledgments here]
