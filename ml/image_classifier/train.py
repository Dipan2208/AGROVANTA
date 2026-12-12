
import os
import json
import numpy as np
import pandas as pd
import tensorflow as tf

from sklearn.utils.class_weight import compute_class_weight

# -----------------------------
# 1. Configuration
# -----------------------------

SEED = 42
IMAGE_SIZE = 160
BATCH_SIZE = 16
EPOCHS = 5

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

MANIFEST_PATH = os.path.join(
    PROJECT_ROOT, "datasets", "processed",
    "plantvillage_manifest.csv"
)

MODEL_DIR = os.path.join(PROJECT_ROOT, "models")
os.makedirs(MODEL_DIR, exist_ok=True)

MODEL_PATH = os.path.join(
    MODEL_DIR, "plant_disease_mobilenetv2.keras"
)

CLASS_NAMES_PATH = os.path.join(
    MODEL_DIR, "class_names.json"
)

tf.keras.utils.set_random_seed(SEED)
tf.config.threading.set_intra_op_parallelism_threads(4)
tf.config.threading.set_inter_op_parallelism_threads(2)

# -----------------------------
# 2. Load dataset manifest
# -----------------------------

df = pd.read_csv(MANIFEST_PATH)

class_names = sorted(df["label"].unique().tolist())
class_to_index = {
    name: index for index, name in enumerate(class_names)
}

df["label_id"] = df["label"].map(class_to_index)

print("Classes:", len(class_names))
print("Training:", len(df[df["split"] == "train"]))
print("Validation:", len(df[df["split"] == "validation"]))
print("Testing:", len(df[df["split"] == "test"]))

with open(CLASS_NAMES_PATH, "w", encoding="utf-8") as f:
    json.dump(class_names, f, indent=4)

# -----------------------------
# 3. Image loading pipeline
# -----------------------------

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


train_df = df[df["split"] == "train"]
val_df = df[df["split"] == "validation"]

train_dataset = create_dataset(train_df, training=True)
val_dataset = create_dataset(val_df)

# -----------------------------
# 4. Handle class imbalance
# -----------------------------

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

# -----------------------------
# 5. Build MobileNetV2 model
# -----------------------------

augmentation = tf.keras.Sequential([
    tf.keras.layers.RandomFlip("horizontal"),
    tf.keras.layers.RandomRotation(0.1),
])

base_model = tf.keras.applications.MobileNetV2(
    input_shape=(IMAGE_SIZE, IMAGE_SIZE, 3),
    include_top=False,
    weights="imagenet"
)

# Initially freeze pretrained feature extractor.
base_model.trainable = False

inputs = tf.keras.Input(
    shape=(IMAGE_SIZE, IMAGE_SIZE, 3)
)

x = augmentation(inputs)

x = tf.keras.applications.mobilenet_v2.preprocess_input(x)

x = base_model(x, training=False)

x = tf.keras.layers.GlobalAveragePooling2D()(x)

x = tf.keras.layers.Dropout(0.3)(x)

outputs = tf.keras.layers.Dense(
    len(class_names),
    activation="softmax"
)(x)

model = tf.keras.Model(inputs, outputs)

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)

model.summary()

# -----------------------------
# 6. Training callbacks
# -----------------------------

callbacks = [
    tf.keras.callbacks.ModelCheckpoint(
        MODEL_PATH,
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
        min_lr=1e-6,
        verbose=1
    )
]

# -----------------------------
# 7. Train classification head
# -----------------------------

history = model.fit(
    train_dataset,
    validation_data=val_dataset,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=callbacks
)

# -----------------------------
# 8. Save training history
# -----------------------------

history_path = os.path.join(
    MODEL_DIR, "training_history.json"
)

with open(history_path, "w", encoding="utf-8") as f:
    json.dump(history.history, f, indent=4)

print("\nTRAINING PHASE 1 COMPLETED")
print("Best model:", MODEL_PATH)
print("Class names:", CLASS_NAMES_PATH)
print("Training history:", history_path)
