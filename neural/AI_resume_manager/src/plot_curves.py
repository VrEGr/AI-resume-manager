import json
import matplotlib.pyplot as plt

with open("runs/history.json", encoding="utf-8") as f:
    h = json.load(f)

fig, ax1 = plt.subplots(figsize=(8, 4.5))
ax1.plot(h["epoch"], h["train_loss"], marker="o", color="#A63D55", linewidth=2, label="Train Loss")
ax1.set_xlabel("Эпоха")
ax1.set_ylabel("Train Loss", color="#A63D55")
ax1.tick_params(axis="y", labelcolor="#A63D55")
ax1.set_xticks(h["epoch"])
ax1.grid(alpha=0.3)

ax2 = ax1.twinx()
ax2.plot(h["epoch"], h["val_mse"], marker="s", color="#596447", linewidth=2, label="Val MSE")
ax2.set_ylabel("Val MSE", color="#596447")
ax2.tick_params(axis="y", labelcolor="#596447")

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")

plt.title("Кривые обучения RuBERT + LoRA (r=8)")
plt.tight_layout()
plt.savefig("runs/learning_curves.png", dpi=200)
print("График сохранён: runs/learning_curves.png")