
import os
import json
import argparse
import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt

from PIL import Image

# --------------------------------
# 1. Configuration
# --------------------------------

IMAGE_SIZE = 160

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

MODEL_PATH = os.path.join(
    PROJECT_ROOT,
    "models",
    "plant_disease_mobilenetv2_finetuned.keras"
)

CLASS_NAMES_PATH = os.path.join(
    PROJECT_ROOT,
    "models",
    "class_names.json"
)

OUTPUT_DIR = os.path.join(
    PROJECT_ROOT,
    "experiments",
    "gradcam"
)

os.makedirs(OUTPUT_DIR, exist_ok=True)

# --------------------------------
# 2. Load model
# --------------------------------

print("Loading fine-tuned model...")

model = tf.keras.models.load_model(MODEL_PATH)

with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as f:
    class_names = json.load(f)

augmentation = model.get_layer("sequential")
base_model = model.get_layer("mobilenetv2_1.00_160")
pooling = model.get_layer("global_average_pooling2d")
dropout = model.get_layer("dropout")
classifier = model.get_layer("dense")

# --------------------------------
# 3. Create feature extractor
# --------------------------------

target_layer = base_model.get_layer("out_relu")

feature_extractor = tf.keras.Model(
    inputs=base_model.inputs,
    outputs=target_layer.output
)

# --------------------------------
# 4. Generate class-specific Grad-CAM
# --------------------------------

def generate_gradcam(image_tensor, target_index=None):

    with tf.GradientTape() as tape:

        augmented = augmentation(
            image_tensor,
            training=False
        )

        preprocessed = (
            tf.keras.applications.mobilenet_v2.preprocess_input(
                augmented
            )
        )

        feature_maps = feature_extractor(
            preprocessed,
            training=False
        )

        pooled = pooling(feature_maps)

        dropped = dropout(
            pooled,
            training=False
        )

        predictions = classifier(dropped)

        # Use predicted class if no target class is specified.
        if target_index is None:
            target_index = int(
                tf.argmax(predictions[0]).numpy()
            )

        class_score = predictions[:, target_index]

    gradients = tape.gradient(
        class_score,
        feature_maps
    )

    if gradients is None:
        raise RuntimeError(
            "Grad-CAM gradients could not be calculated."
        )

    weights = tf.reduce_mean(
        gradients,
        axis=(1, 2)
    )

    heatmap = tf.reduce_sum(
        feature_maps[0] * weights[0],
        axis=-1
    )

    heatmap = tf.maximum(heatmap, 0)

    heatmap = heatmap / (
        tf.reduce_max(heatmap) +
        tf.keras.backend.epsilon()
    )

    return heatmap.numpy(), predictions.numpy()[0]


# --------------------------------
# 5. Resize heatmap
# --------------------------------

def resize_heatmap(heatmap, original_size):

    heatmap_image = Image.fromarray(
        np.uint8(255 * heatmap)
    )

    heatmap_image = heatmap_image.resize(
        original_size,
        Image.Resampling.BILINEAR
    )

    return np.asarray(
        heatmap_image,
        dtype=np.float32
    ) / 255.0


# --------------------------------
# 6. Process image and compare classes
# --------------------------------

def process_image(image_path, true_class):

    if not os.path.isfile(image_path):
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    if true_class not in class_names:
        raise ValueError(
            f"Class not found in class_names.json: {true_class}"
        )

    original_image = Image.open(
        image_path
    ).convert("RGB")

    resized_image = original_image.resize(
        (IMAGE_SIZE, IMAGE_SIZE)
    )

    image_array = np.asarray(
        resized_image,
        dtype=np.float32
    )

    image_tensor = tf.convert_to_tensor(
        image_array[None, ...]
    )

    # --------------------------------
    # 7. Get model prediction
    # --------------------------------

    predicted_heatmap, predictions = generate_gradcam(
        image_tensor
    )

    predicted_index = int(np.argmax(predictions))

    predicted_class = class_names[predicted_index]

    confidence = float(
        predictions[predicted_index] * 100
    )

    true_index = class_names.index(true_class)

    # --------------------------------
    # 8. Generate actual-class Grad-CAM
    # --------------------------------

    actual_heatmap, _ = generate_gradcam(
        image_tensor,
        target_index=true_index
    )

    print("\n========== CLASS COMPARISON ==========")

    print("Actual class:", true_class)
    print("Predicted class:", predicted_class)
    print(f"Prediction confidence: {confidence:.2f}%")

    print("\nPredicted class index:", predicted_index)
    print("Actual class index:", true_index)

    # --------------------------------
    # 9. Resize both heatmaps
    # --------------------------------

    predicted_heatmap = resize_heatmap(
        predicted_heatmap,
        original_image.size
    )

    actual_heatmap = resize_heatmap(
        actual_heatmap,
        original_image.size
    )

    original_array = np.asarray(original_image)

    # --------------------------------
    # 10. Create comparison visualization
    # --------------------------------

    fig, axes = plt.subplots(
        1, 5,
        figsize=(24, 5)
    )

    axes[0].imshow(original_array)
    axes[0].set_title("Original Leaf")

    axes[1].imshow(
        predicted_heatmap,
        cmap="jet"
    )
    axes[1].set_title(
        "Predicted Class Heatmap\nPotato Early Blight"
    )

    axes[2].imshow(original_array)
    axes[2].imshow(
        predicted_heatmap,
        cmap="jet",
        alpha=0.4
    )
    axes[2].set_title("Predicted Class Overlay")

    axes[3].imshow(
        actual_heatmap,
        cmap="jet"
    )
    axes[3].set_title(
        "Actual Class Heatmap\nTomato Septoria Leaf Spot"
    )

    axes[4].imshow(original_array)
    axes[4].imshow(
        actual_heatmap,
        cmap="jet",
        alpha=0.4
    )
    axes[4].set_title("Actual Class Overlay")

    for ax in axes:
        ax.axis("off")

    fig.suptitle(
        f"Grad-CAM Class Comparison\n"
        f"Prediction: {predicted_class} | "
        f"Confidence: {confidence:.2f}%",
        fontsize=13
    )

    plt.tight_layout()

    # --------------------------------
    # 11. Save output
    # --------------------------------

    output_path = os.path.join(
        OUTPUT_DIR,
        os.path.splitext(
            os.path.basename(image_path)
        )[0] + "_gradcam_comparison.png"
    )

    plt.savefig(
        output_path,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("\nComparison visualization saved:")
    print(output_path)


# --------------------------------
# 12. Run from terminal
# --------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Compare predicted and actual class Grad-CAM"
    )

    parser.add_argument(
        "--image",
        required=True,
        help="Path to plant leaf image"
    )

    parser.add_argument(
        "--true-class",
        required=True,
        help="Actual disease class from dataset"
    )

    args = parser.parse_args()

    process_image(
        args.image,
        args.true_class
    )
