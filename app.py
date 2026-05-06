import io, torch, uvicorn, base64, cv2, numpy as np
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from torchvision import models, transforms

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

def get_model():
    model = models.efficientnet_b0()
    model.classifier = torch.nn.Sequential(
        torch.nn.Dropout(p=0.3, inplace=True),
        torch.nn.Linear(1280, 512),
        torch.nn.ReLU(),
        torch.nn.Dropout(0.5),
        torch.nn.Linear(512, 2)
    )
    model.load_state_dict(torch.load("deepfake_model_final.pth", map_location=DEVICE))
    return model.to(DEVICE).eval()

model = get_model()
preprocess = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

def generate_gradcam(input_tensor, model):
    # Set to train mode to enable gradient tracking
    model.train() 
    
    # 1. Forward pass: Extract features
    features = model.features(input_tensor)
    features.retain_grad() # Crucial: Tell PyTorch to keep these gradients
    
    # 2. Continue Forward pass through the rest of the model
    x = model.avgpool(features)
    x = torch.flatten(x, 1)
    output = model.classifier(x)
    
    # 3. Backward pass
    target = output[:, 0] # Target the FAKE class
    model.zero_grad()
    target.backward()
    
    # 4. Extract gradients
    gradients = features.grad
    if gradients is None:
        return np.zeros((7, 7)) # Safety fallback

    # 5. Pool gradients and weight features
    pooled_gradients = torch.mean(gradients, dim=[0, 2, 3])
    for i in range(gradients.shape[1]):
        features[:, i, :, :] *= pooled_gradients[i]
        
    heatmap = torch.mean(features, dim=1).squeeze()
    heatmap = np.maximum(heatmap.detach().cpu().numpy(), 0)
    heatmap /= (np.max(heatmap) + 1e-8)
    
    model.eval() # Set back to evaluation mode
    return heatmap

@app.post("/predict_v2")
async def predict_v2(file: UploadFile = File(...)):
    try:
        img_bytes = await file.read()
        image = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        input_tensor = preprocess(image).unsqueeze(0).to(DEVICE)
        
        # Binary prediction pass
        with torch.no_grad():
            output = model(input_tensor)
            probs = torch.nn.functional.softmax(output, dim=1)
            conf, pred = torch.max(probs, 1)
            label = "REAL" if pred.item() == 1 else "FAKE"

        heatmap_base64 = ""
        if label == "FAKE":
            # Enable gradients specifically for the XAI pass
            torch.set_grad_enabled(True)
            heatmap = generate_gradcam(input_tensor, model)
            heatmap_color = cv2.applyColorMap(np.uint8(255 * heatmap), cv2.COLORMAP_JET)
            heatmap_color = cv2.resize(heatmap_color, (224, 224))
            _, buffer = cv2.imencode('.jpg', heatmap_color)
            heatmap_base64 = base64.b64encode(buffer).decode('utf-8')
            torch.set_grad_enabled(False)

        print(f"Terminal Log: {label} ({round(conf.item()*100, 2)}%)")

        return {
            "label": label,
            "confidence": round(conf.item() * 100, 2),
            "heatmap": heatmap_base64,
            "reason": "Forensic artifacts detected." if label == "FAKE" else "Authentic facial patterns."
        }
    except Exception as e:
        print(f"Inference Error: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)