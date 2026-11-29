import numpy as np
import pandas as pd
from pathlib import Path
# Reproducible synthetic dataset
np.random.seed(42)
SAMPLES = 2000
SUBCARRIERS = 64
OUTPUT = Path("data/synthetic_csi.csv")
def generate_sample(label):
    # Baseline channel amplitude
    base = np.random.normal(50, 3, SUBCARRIERS)
    if label == 1:
        # Simulated movement introduces stronger fluctuations
        movement = np.random.normal(0, 12, SUBCARRIERS)
        signal = base + movement
    else:
        # Empty-room signal remains relatively stable
        noise = np.random.normal(0, 2, SUBCARRIERS)
        signal = base + noise
    return np.abs(signal)
rows = []
for i in range(SAMPLES):
    label = 0 if i < SAMPLES // 2 else 1
    amplitude = generate_sample(label)
    row = {
        "sample_id": i,
        "timestamp": i,
        "label": label
    }
    for j, value in enumerate(amplitude):
        row[f"subcarrier_{j}"] = round(float(value), 4)
    rows.append(row)
df = pd.DataFrame(rows)
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT, index=False)
print("Synthetic CSI dataset generated successfully.")
print(f"Samples: {len(df)}")
print(f"Subcarriers per sample: {SUBCARRIERS}")
print("\nClass distribution:")
print(df["label"].value_counts().rename(index={
    0: "Empty room",
    1: "Human movement"
}))
print(f"\nSaved to: {OUTPUT}")
