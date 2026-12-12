
import os
import pandas as pd
from sklearn.model_selection import train_test_split

# Dataset location
DATASET_DIR = r"C:\tfds\PlantVillage\Plant_leave_diseases_dataset_without_augmentation"

# Output location
OUTPUT_DIR = "datasets/processed"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Supported image formats
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp")

records = []

# Collect images and labels
for class_name in sorted(os.listdir(DATASET_DIR)):

    class_path = os.path.join(DATASET_DIR, class_name)

    if not os.path.isdir(class_path):
        continue

    # Exclude background images
    if class_name == "Background_without_leaves":
        continue

    for filename in os.listdir(class_path):

        if filename.lower().endswith(IMAGE_EXTENSIONS):

            records.append({
                "image_path": os.path.join(class_path, filename),
                "label": class_name
            })

# Create DataFrame
df = pd.DataFrame(records)

print("Total images:", len(df))
print("Total classes:", df["label"].nunique())

# Split: 70% training, 30% temporary
train_df, temp_df = train_test_split(
    df,
    test_size=0.30,
    stratify=df["label"],
    random_state=42
)

# Split temporary: 15% validation, 15% testing
val_df, test_df = train_test_split(
    temp_df,
    test_size=0.50,
    stratify=temp_df["label"],
    random_state=42
)

# Assign split names
train_df["split"] = "train"
val_df["split"] = "validation"
test_df["split"] = "test"

# Combine
final_df = pd.concat(
    [train_df, val_df, test_df],
    ignore_index=True
)

# Save manifest
output_file = os.path.join(OUTPUT_DIR, "plantvillage_manifest.csv")
final_df.to_csv(output_file, index=False)

print("\nDataset split completed!")
print("Training images:", len(train_df))
print("Validation images:", len(val_df))
print("Testing images:", len(test_df))
print("Manifest saved:", output_file)

print("\nClass distribution:")
print(final_df.groupby(["label", "split"]).size().unstack(fill_value=0))