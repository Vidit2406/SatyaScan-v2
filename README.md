SatyaScan v2: Explainable Deepfake DetectionSatyaScan v2 is a forensic-grade tool designed to verify the authenticity (veracity) of image and video media.





Privacy \& XAI Focus

* Local Privacy: The tool utilizes a "Zero-Transmission" setup. All media processing occurs on your localhost, ensuring that no sensitive data is leaked to the cloud.
* Interpretability (XAI): Instead of just providing a "Real" or "Fake" label, the tool offers visual proof via Grad-CAM heatmaps. This highlights exactly which pixels the model identified as suspicious or manipulated.
* The Rudra Dilemma: Specifically designed to run on standard laptop CPUs without the need for heavy GPUs, achieving high speed with approximately 1.04s latency.







Performance Metrics

* Accuracy: 88.74%
* AUC Score: 0.93
* Detection Engine: Built on an EfficientNet-B0 backbone and incorporates a Temporal Voting mechanism for video analysis.

