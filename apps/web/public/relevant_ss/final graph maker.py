import matplotlib.pyplot as plt
import numpy as np
import os

# ================================
# DATA
# ================================
models = [
    "Naive_Bayes", "XGBoost", "SVC_rbf", "Attention_BiLSTM",
    "Decision_Tree", "KNN", "Random_Forest", "Logistic_Regression"
]

train_time = np.array([1.10, 182.39, 7030.89, 18732.59, 8, 0.49, 351, 121.5])
predict_time = np.array([3.75, 1.22, 5.0, 0.32, 0.4, 752.64, 1.1, 0.8])

baseline_train = train_time[0]
baseline_predict = predict_time[0]

x = np.arange(len(models))
width = 0.35

# ================================
# SAVE DIRECTORY
# ================================
SAVE_DIR = r"D:\final_year_project\model_analysis"
os.makedirs(SAVE_DIR, exist_ok=True)

save_path = os.path.join(SAVE_DIR, "training_vs_inference_time.png")

# ================================
# PLOT
# ================================
plt.figure(figsize=(14, 6))

plt.bar(x - width/2, train_time, width, label="Train Time (s)")
plt.bar(x + width/2, predict_time, width, label="Predict Time (s)")

# Baseline lines
plt.axhline(baseline_train, color='red', linestyle='--', linewidth=2,
            label=f"Baseline Train = {baseline_train}s")
plt.axhline(baseline_predict, color='green', linestyle='--', linewidth=2,
            label=f"Baseline Predict = {baseline_predict}s")

plt.xticks(x, models, rotation=45, ha="right")
plt.ylabel("Time (s)")
plt.title("Training Time vs Prediction Time (Log Scale)\nBaseline = Naive Bayes")
plt.yscale("log")

plt.legend()
plt.tight_layout()

# ================================
# SAVE PNG
# ================================
plt.savefig(save_path, dpi=300)
plt.close()

print("Saved:", save_path)
