
import os
import json
import numpy as np
import pandas as pd
import tensorflow as tf
import matplotlib.pyplot as plt

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix
)

# Configuration
IMAGE_SIZE = 160
BATCH_SIZE = 16

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

MANIFEST = os.path.join(
    ROOT, "datasets", "processed", "plantvillage_manifest.csv"
)

MODEL_PATH = os.path.join(
    ROOT, "models", "plant_disease_mobilenetv2_finetuned.keras"
)

CLASS_PATH = os.path.join(ROOT, "models", "class_names.json")

RESULTS_DIR = os.path.join(ROOT, "experiments", "evaluation_finetuned")
os.makedirs(RESULTS_DIR, exist_ok=True)

tf.config.threading.set_intra_op_parallelism_threads(4)
tf.config.threading.set_inter_op_parallelism_threads(2)

# Load class names and model
with open(CLASS_PATH, "r", encoding="utf-8") as f:
    class_names = json.load(f)

model = tf.keras.models.load_model(MODEL_PATH)

# Load untouched test split
df = pd.read_csv(MANIFEST)
test_df = df[df["split"] == "test"].copy()

class_to_index = {
    name: index for index, name in enumerate(class_names)
}

test_df["label_id"] = test_df["label"].map(class_to_index)

print("Test images:", len(test_df))
print("Classes:", len(class_names))

# Image preprocessing
def load_image(path, label):
    image = tf.io.read_file(path)

    image = tf.io.decode_image(
        image,
        channels=3,
        expand_animations=False
    )

    image.set_shape([None, None, 3])

    image = tf.image.resize(
        image,
        [IMAGE_SIZE, IMAGE_SIZE]
    )

    image = tf.cast(image, tf.float32)

    return image, label


test_dataset = tf.data.Dataset.from_tensor_slices(
    (
        test_df["image_path"].values,
        test_df["label_id"].values.astype(np.int32)
    )
)

test_dataset = test_dataset.map(
    load_image,
    num_parallel_calls=tf.data.AUTOTUNE
)

test_dataset = test_dataset.batch(BATCH_SIZE)
test_dataset = test_dataset.prefetch(tf.data.AUTOTUNE)

# Predict
y_true = test_df["label_id"].values.astype(np.int32)

probabilities = model.predict(test_dataset, verbose=1)
y_pred = np.argmax(probabilities, axis=1)

# Overall metrics
accuracy = accuracy_score(y_true, y_pred)

macro_precision = precision_score(
    y_true, y_pred, average="macro", zero_division=0
)

macro_recall = recall_score(
    y_true, y_pred, average="macro", zero_division=0
)

macro_f1 = f1_score(
    y_true, y_pred, average="macro", zero_division=0
)

weighted_f1 = f1_score(
    y_true, y_pred, average="weighted", zero_division=0
)

print("\n========== TEST RESULTS ==========")
print(f"Accuracy:         {accuracy:.4f}")
print(f"Macro Precision:  {macro_precision:.4f}")
print(f"Macro Recall:     {macro_recall:.4f}")
print(f"Macro F1-score:   {macro_f1:.4f}")
print(f"Weighted F1:      {weighted_f1:.4f}")

# Per-class report
report = classification_report(
    y_true,
    y_pred,
    labels=np.arange(len(class_names)),
    target_names=class_names,
    output_dict=True,
    zero_division=0
)

report_df = pd.DataFrame(report).transpose()

report_df.to_csv(
    os.path.join(RESULTS_DIR, "classification_report.csv")
)

# Save summary
summary = {
    "test_images": int(len(test_df)),
    "number_of_classes": len(class_names),
    "accuracy": float(accuracy),
    "macro_precision": float(macro_precision),
    "macro_recall": float(macro_recall),
    "macro_f1": float(macro_f1),
    "weighted_f1": float(weighted_f1)
}

with open(
    os.path.join(RESULTS_DIR, "test_metrics.json"),
    "w",
    encoding="utf-8"
) as f:
    json.dump(summary, f, indent=4)

# Confusion matrix
cm = confusion_matrix(
    y_true,
    y_pred,
    labels=np.arange(len(class_names))
)

plt.figure(figsize=(22, 20))
plt.imshow(cm, interpolation="nearest")
plt.title("Plant Disease Classification - Confusion Matrix")
plt.colorbar()

plt.xticks(
    np.arange(len(class_names)),
    class_names,
    rotation=90,
    fontsize=7
)

plt.yticks(
    np.arange(len(class_names)),
    class_names,
    fontsize=7
)

plt.xlabel("Predicted Class")
plt.ylabel("Actual Class")
plt.tight_layout()

plt.savefig(
    os.path.join(RESULTS_DIR, "confusion_matrix.png"),
    dpi=200
)

plt.close()

print("\nEvaluation completed.")
print("Results saved in:", RESULTS_DIR)
