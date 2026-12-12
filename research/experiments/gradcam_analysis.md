\# Grad-CAM Analysis — Farmer Advisory Chatbot



\## Experiment: High-Confidence Misclassification



\### Objective

To investigate the visual regions influencing the fine-tuned MobileNetV2 model's predictions using Grad-CAM.



\### Test Image Details

\- Actual class: Tomato\_\_\_Septoria\_leaf\_spot

\- Predicted class: Potato\_\_\_Early\_blight

\- Prediction confidence: 96.71%

\- Dataset: PlantVillage

\- Evaluation split: Test



\### Observations

1\. The model incorrectly classified a Tomato Septoria leaf spot image as Potato Early blight.

2\. The predicted-class heatmap showed strong activation in the right-central leaf region.

3\. The actual-class heatmap showed strong activation near the lower-left region.

4\. Neither heatmap showed clearly localized attention around the most visually apparent lesion cluster.



\### Interpretation

This high-confidence misclassification raises questions about the model's disease-related feature representations and prediction reliability.



This is a qualitative observation from one image and does not establish a general model limitation.



\### Visualization

File: experiments/gradcam/image (12)\_gradcam\_comparison.png



\### Next Steps

\- Analyse correctly classified examples.

\- Analyse additional misclassified examples.

\- Investigate prediction uncertainty.

\- Conduct external evaluation using compatible PlantDoc categories.



