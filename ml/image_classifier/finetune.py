
import os
import json
import numpy as np
import pandas as pd
import tensorflow as tf

from sklearn.utils.class_weight import compute_class_weight

# --------------------------------
# 1. Configuration
# --------------------------------

SEED = 42
IMAGE_SIZE = 160
BATCH_SIZE = 16
EPOCHS = 5
LEARNING_RATE = 0.00001

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

MANIFEST_PATH = os.path.join(
    PROJECT_ROOT, "datasets", "processed",
    "plantvillage_manifest.csv"
)

MODEL_DIR = os.path.join(PROJECT_ROOT, "models")

BASELINE_MODEL_PATH = os.path.join(
    MODEL_DIR, "plant_disease_mobilenetv2_phase1.keras"
)

FINETUNED_MODEL_PATH = os.path.join(
    MODEL_DIR, "plant_disease_mobilenetv2_finetuned.keras"
)

CLASS_NAMES_PATH = os.path.join(
    MODEL_DIR, "class_names.json"
)

tf.keras.utils.set_random_seed(SEED)
tf.config.threading.set_intra_op_parallelism_threads(4)
tf.config.threading.set_inter_op_parallelism_threads(2)

# --------------------------------
# 2. Load dataset
# --------------------------------

df = pd.read_csv(MANIFEST_PATH)

with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as f:
    class_names = json.load(f)

class_to_index = {
    name: index for index, name in enumerate(class_names)
}

df["label_id"] = df["label"].map(class_to_index)

train_df = df[df["split"] == "train"]
val_df = df[df["split"] == "validation"]

print("Classes:", len(class_names))
print("Training images:", len(train_df))
print("Validation images:", len(val_df))

# --------------------------------
# 3. Image pipeline
# --------------------------------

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


def create_dataset(dataframe, training=False):
    paths = dataframe["image_path"].values
    labels = dataframe["label_id"].values.astype(np.int32)

    dataset = tf.data.Dataset.from_tensor_slices(
        (paths, labels)
    )

    if training:
        dataset = dataset.shuffle(
            buffer_size=len(dataframe),
            seed=SEED
        )

    dataset = dataset.map(
        load_image,
        num_parallel_calls=tf.data.AUTOTUNE
    )

    dataset = dataset.batch(BATCH_SIZE)
    dataset = dataset.prefetch(tf.data.AUTOTUNE)

    return dataset


train_dataset = create_dataset(train_df, training=True)
val_dataset = create_dataset(val_df)

# --------------------------------
# 4. Class weights
# --------------------------------

weights = compute_class_weight(
    class_weight="balanced",
    classes=np.arange(len(class_names)),
    y=train_df["label_id"].values
)

class_weights = {
    index: float(weight)
    for index, weight in enumerate(weights)
}

print("Class weights calculated.")

# --------------------------------
# 5. Load Phase 1 model
# --------------------------------

print("\nLoading Phase 1 model...")

model = tf.keras.models.load_model(
    BASELINE_MODEL_PATH
)

base_model = model.get_layer("mobilenetv2_1.00_160")

print("Baseline model loaded.")
print("Backbone layers:", len(base_model.layers))

# --------------------------------
# 6. Selective fine-tuning
# --------------------------------

# First enable the backbone.
base_model.trainable = True

# Keep earlier layers frozen.
# Only deeper layers will be fine-tuned.
fine_tune_from = 100

for layer in base_model.layers[:fine_tune_from]:
    layer.trainable = False

for layer in base_model.layers[fine_tune_from:]:
    # Batch Normalization remains frozen.
    if isinstance(layer, tf.keras.layers.BatchNormalization):
        layer.trainable = False
    else:
        layer.trainable = True

print("\nFine-tuning configuration:")
print("Fine-tuning starts from layer:", fine_tune_from)
print(
    "Trainable backbone layers:",
    sum(1 for layer in base_model.layers if layer.trainable)
)

print(
    "Trainable parameters:",
    sum(
        int(np.prod(variable.shape))
        for variable in model.trainable_variables
    )
)

# --------------------------------
# 7. Compile with low learning rate
# --------------------------------

model.compile(
    optimizer=tf.keras.optimizers.Adam(
        learning_rate=LEARNING_RATE
    ),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)

# --------------------------------
# 8. Callbacks
# --------------------------------

callbacks = [
    tf.keras.callbacks.ModelCheckpoint(
        FINETUNED_MODEL_PATH,
        monitor="val_loss",
        save_best_only=True,
        verbose=1
    ),

    tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=2,
        restore_best_weights=True,
        verbose=1
    ),

    tf.keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.2,
        patience=1,
        min_lr=1e-7,
        verbose=1
    )
]

# --------------------------------
# 9. Fine-tune model
# --------------------------------

history = model.fit(
    train_dataset,
    validation_data=val_dataset,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=callbacks
)

# --------------------------------
# 10. Save fine-tuning history
# --------------------------------

history_path = os.path.join(
    MODEL_DIR,
    "finetuning_history.json"
)

with open(history_path, "w", encoding="utf-8") as f:
    json.dump(history.history, f, indent=4)

print("\nPHASE 2 FINE-TUNING COMPLETED")
print("Fine-tuned model:", FINETUNED_MODEL_PATH)
print("Fine-tuning history:", history_path)
