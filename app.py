import base64
import io
import logging
import os

import cv2
import numpy as np
import torch
import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError
from torchvision import models, transforms

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="SatyaScan v2 API")

allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "*").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
MODEL_PATH = os.getenv("MODEL_PATH", "deepfake_model_final.pth")


def get_model():
    model = models.efficientnet_b0()
    model.classifier = torch.nn.Sequential(
        torch.nn.Dropout(p=0.3, inplace=True),
        torch.nn.Linear(1280, 512),
        torch.nn.ReLU(),
        torch.nn.Dropout(0.5),
        torch.nn.Linear(512, 2),
    )
    state_dict = torch.load(MODEL_PATH, map_location=DEVICE, weights_only=True)
    model.load_state_dict(state_dict)
    return model.to(DEVICE).eval()


model = get_model()
preprocess = transforms.Compose(
    [
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]
)


def generate_gradcam(input_tensor, target_model):
    # eval() mode chalu rakhenge taaki BatchNorm stats aur Dropout corrupt na hon
    with torch.enable_grad():
        features = target_model.features(input_tensor)
        features.retain_grad()

        x = target_model.avgpool(features)
        x = torch.flatten(x, 1)
        output = target_model.classifier(x)

        target = output[:, 0]  # Target the FAKE class
        target_model.zero_grad(set_to_none=True)
        target.backward()

        gradients = features.grad
        if gradients is None:
            return np.zeros((7, 7), dtype=np.float32)

        pooled_gradients = torch.mean(gradients, dim=[0, 2, 3])
        weighted_features = features * pooled_gradients.view(1, -1, 1, 1)

        heatmap = torch.mean(weighted_features, dim=1).squeeze()
        heatmap = np.maximum(heatmap.detach().cpu().numpy(), 0)
        heatmap /= np.max(heatmap) + 1e-8

    target_model.zero_grad(set_to_none=True)
    return heatmap


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "model": "EfficientNet-B0",
        "device": DEVICE,
    }


@app.post("/predict_v2")
async def predict_v2(file: UploadFile = File(...)):
    try:
        img_bytes = await file.read()
        image = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    except (UnidentifiedImageError, ValueError) as exc:
        logger.warning("Invalid image upload: %s", exc)
        raise HTTPException(
            status_code=400, detail="Invalid or corrupted image file."
        ) from exc

    try:
        input_tensor = preprocess(image).unsqueeze(0).to(DEVICE)

        with torch.no_grad():
            output = model(input_tensor)
            probs = torch.nn.functional.softmax(output, dim=1)
            conf, pred = torch.max(probs, 1)
            label = "REAL" if pred.item() == 1 else "FAKE"

        heatmap_base64 = ""
        if label == "FAKE":
            heatmap = generate_gradcam(input_tensor, model)
            heatmap_color = cv2.applyColorMap(
                np.uint8(255 * heatmap), cv2.COLORMAP_JET
            )
            heatmap_color = cv2.resize(heatmap_color, (224, 224))
            success, buffer = cv2.imencode(".jpg", heatmap_color)
            if success:
                heatmap_base64 = base64.b64encode(buffer).decode("utf-8")

        confidence = round(conf.item() * 100, 2)
        logger.info("Prediction: %s (%.2f%%)", label, confidence)

        return {
            "label": label,
            "confidence": confidence,
            "heatmap": heatmap_base64,
            "reason": (
                "Forensic artifacts detected."
                if label == "FAKE"
                else "Authentic facial patterns."
            ),
        }
    except Exception as exc:
        logger.exception("Inference error: %s", exc)
        raise HTTPException(
            status_code=500, detail="Internal inference error."
        ) from exc


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)