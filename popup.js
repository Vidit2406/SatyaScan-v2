document.addEventListener("DOMContentLoaded", () => {
    const imageInput = document.getElementById("imageInput");
    const preview = document.getElementById("preview");
    const videoPreview = document.getElementById("videoPreview");
    const previewContainer = document.getElementById("preview-container");
    const detectBtn = document.getElementById("detectBtn");
    const loader = document.getElementById("loader");
    const resultBox = document.getElementById("result");
    const resultText = document.getElementById("resultText");
    const diagnosticView = document.getElementById("diagnostic-view");
    const heatmapImg = document.getElementById("heatmapImg");
    const reasonText = document.getElementById("reasonText");
    const consistencyBar = document.getElementById("consistencyBar");

    imageInput.addEventListener("change", (e) => {
        const file = e.target.files[0];
        if (!file) return;
        const url = URL.createObjectURL(file);
        previewContainer.classList.remove("hidden");
        diagnosticView.classList.add("hidden");
        resultBox.classList.add("hidden");
        
        if (file.type.startsWith("video/")) {
            preview.classList.add("hidden");
            videoPreview.classList.remove("hidden");
            videoPreview.src = url;
            videoPreview.load();
        } else {
            videoPreview.classList.add("hidden");
            preview.classList.remove("hidden");
            preview.src = url;
        }
    });

    detectBtn.addEventListener("click", async () => {
        const file = imageInput.files[0];
        if (!file) return alert("Please select a file.");

        loader.classList.remove("hidden");
        resultBox.classList.add("hidden");
        diagnosticView.classList.add("hidden");

        if (file.type.startsWith("video/")) {
            await processVideo(file);
        } else {
            await processImage(file);
        }
        loader.classList.add("hidden");
    });

    async function processImage(file) {
        const formData = new FormData();
        formData.append("file", file);
        try {
            const response = await fetch("http://127.0.0.1:8000/predict_v2", {
                method: "POST",
                body: formData
            });
            const data = await response.json();
            updateUI(data, 100);
        } catch (err) {
            showError("Server Offline. Check Terminal.");
        }
    }

    async function processVideo(file) {
        const video = document.createElement("video");
        video.src = URL.createObjectURL(file);
        video.muted = true;
        await new Promise(res => video.onloadedmetadata = res);

        const duration = video.duration;
        const totalFrames = 5;
        let fakeCount = 0;
        let bestFake = null;
        let bestReal = null;
        let maxFakeConf = -1;
        let maxRealConf = -1;

        for (let i = 0; i < totalFrames; i++) {
            video.currentTime = (duration / totalFrames) * i + 0.1;
            await new Promise(res => video.onseeked = res);

            const blob = await captureFrame(video);
            const formData = new FormData();
            formData.append("file", blob, `frame_${i}.jpg`);

            try {
                const response = await fetch("http://127.0.0.1:8000/predict_v2", {
                    method: "POST",
                    body: formData
                });
                const data = await response.json();
                
                if (data.label === "FAKE") {
                    fakeCount++;
                    if (data.confidence > maxFakeConf) {
                        maxFakeConf = data.confidence;
                        bestFake = data;
                    }
                } else {
                    if (data.confidence > maxRealConf) {
                        maxRealConf = data.confidence;
                        bestReal = data;
                    }
                }
            } catch (err) {
                console.error("Analysis skip:", err);
            }
        }

        const consistency = (fakeCount / totalFrames) * 100;
        
        const finalData = bestFake ? bestFake : bestReal;

        if (finalData) {
            updateUI(finalData, consistency);
        } else {
            showError("Analysis Failed. Check app.py terminal.");
        }
        URL.revokeObjectURL(video.src);
    }

    function captureFrame(video) {
        const canvas = document.createElement("canvas");
        canvas.width = 224; canvas.height = 224;
        const ctx = canvas.getContext("2d");
        ctx.drawImage(video, 0, 0, 224, 224);
        return new Promise(res => canvas.toBlob(res, "image/jpeg", 0.9));
    }

    function updateUI(data, consistency) {
        if (!data || data.error) return showError(data.error || "No response");

        resultBox.classList.remove("hidden");
        resultText.textContent = `${data.label} (${data.confidence.toFixed(2)}%)`;
        const color = data.label === "FAKE" ? "#d40000" : "#008f2d";
        resultText.style.color = color;

        if (data.heatmap && data.label === "FAKE") {
            diagnosticView.classList.remove("hidden");
            heatmapImg.src = `data:image/jpeg;base64,${data.heatmap}`;
            reasonText.textContent = data.reason;
            consistencyBar.style.width = `${consistency}%`;
            consistencyBar.style.backgroundColor = color;
        } else {
            diagnosticView.classList.add("hidden");
        }
    }

    function showError(msg) {
        resultBox.classList.remove("hidden");
        resultText.textContent = msg;
        resultText.style.color = "orange";
    }
});