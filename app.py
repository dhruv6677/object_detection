# from signLanguage.utils.main_utils import decodeImage, encodeImageIntoBase64
# from signLanguage.exception import SignException
# from flask import Flask, request, jsonify, render_template, Response
# import sys
# import os
# import cv2
# import torch
# import numpy as np
# import pathlib
# pathlib.WindowsPath = pathlib.PosixPath

# app = Flask(__name__)

# # Load YOLOv5 model
# MODEL_PATH = "models/best.pt"
# pathlib.PosixPath = pathlib.WindowsPath  # fix Linux->Windows path issue

# model = torch.hub.load('yolov5', 'custom', path=MODEL_PATH, source='local')
# model.conf = 0.15  # confidence threshold

# # ─────────────────────────────────────────────
# # HOME ROUTE
# # ─────────────────────────────────────────────


# @app.route("/")
# def home():
#     return render_template("index.html")


# # ─────────────────────────────────────────────
# # IMAGE PREDICTION ROUTE
# # ─────────────────────────────────────────────
# @app.route("/predict", methods=["POST"])
# def predict():
#     try:
#         # Decode base64 image from request
#         image_data = request.json.get("image")
#         decodeImage(image_data, "input.jpg")

#         # Run prediction
#         img = cv2.imread("input.jpg")
#         results = model(img)

#         # Draw boxes on image
#         result_img = results.render()[0]
#         cv2.imwrite("output.jpg", result_img)

#         # Get detected class names
#         labels = results.pandas().xyxy[0]["name"].tolist()
#         confidences = results.pandas().xyxy[0]["confidence"].tolist()

#         detections = [
#             {"label": label, "confidence": round(float(conf), 2)}
#             for label, conf in zip(labels, confidences)
#         ]

#         # Encode result image to base64
#         encoded_image = encodeImageIntoBase64("output.jpg")

#         return jsonify({
#             "status": "success",
#             "detections": detections,
#             # "image": encoded_image.decode("utf-8")
#             "image": str(encoded_image)
#         })

#     except Exception as e:
#         raise SignException(e, sys)


# # ─────────────────────────────────────────────
# # LIVE WEBCAM ROUTE
# # ─────────────────────────────────────────────
# def generate_frames():
#     cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
#     cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#     cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break

#         results = model(frame)

#         # Print what model sees
#         df = results.pandas().xyxy[0]
#         if len(df) > 0:
#             print(df[["name", "confidence"]])  # ← shows detections in terminal
#         else:
#             print("Nothing detected...")      # ← shows if model sees nothing

#         frame = results.render()[0]
#         _, buffer = cv2.imencode(".jpg", frame)
#         frame_bytes = buffer.tobytes()

#         yield (
#             b"--frame\r\n"
#             b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
#         )

#     cap.release()


# @app.route("/live")
# def live():
#     return render_template("live.html")


# @app.route("/video_feed")
# def video_feed():
#     return Response(
#         generate_frames(),
#         mimetype="multipart/x-mixed-replace; boundary=frame"
#     )


# # ─────────────────────────────────────────────
# # TRAIN ROUTE (optional)
# # ─────────────────────────────────────────────
# @app.route("/train")
# def train():
#     try:
#         from signLanguage.pipeline.training_pipeline import TrainPipeline
#         obj = TrainPipeline()
#         obj.run_pipeline()
#         return jsonify({"status": "success", "message": "Training complete!"})
#     except Exception as e:
#         raise SignException(e, sys)


# # ─────────────────────────────────────────────
# # RUN
# # ─────────────────────────────────────────────
# # if __name__ == "__main__":
# #     app.run(host="0.0.0.0", port=8080, debug=True)
# if __name__ == "__main__":
#     port = int(os.environ.get("PORT", 8000))
#     app.run(host='0.0.0.0', port=port, debug=False)

import torch
import cv2
from signLanguage.utils.main_utils import decodeImage, encodeImageIntoBase64
from signLanguage.exception import SignException
from flask import Flask, request, jsonify, render_template
import sys
import os
import pathlib
pathlib.WindowsPath = pathlib.PosixPath  # model trained on Windows


app = Flask(__name__)

MODEL_PATH = "models/best.pt"
_model = None


def get_model():
    """Load the model on the first request instead of at startup."""
    global _model
    if _model is None:
        _model = torch.hub.load(
            'yolov5', 'custom', path=MODEL_PATH, source='local')
        _model.conf = 0.15
        _model.eval()
    return _model


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():
    try:
        image_data = request.json.get("image")
        decodeImage(image_data, "/tmp/input.jpg")

        img = cv2.imread("/tmp/input.jpg")
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        model = get_model()
        with torch.no_grad():
            results = model(img, size=320)  # smaller size = less memory

        result_img = results.render()[0]
        result_img = cv2.cvtColor(result_img, cv2.COLOR_RGB2BGR)
        cv2.imwrite("/tmp/output.jpg", result_img)

        df = results.pandas().xyxy[0]
        detections = [
            {"label": name, "confidence": round(float(conf), 2)}
            for name, conf in zip(df["name"].tolist(), df["confidence"].tolist())
        ]

        encoded_image = encodeImageIntoBase64("/tmp/output.jpg")

        return jsonify({
            "status": "success",
            "detections": detections,
            "image": str(encoded_image)
        })

    except Exception as e:
        raise SignException(e, sys)


@app.route("/live")
def live():
    # live.html must capture webcam frames in the browser (getUserMedia)
    # and POST them to /predict. The server has no camera.
    return render_template("live.html")


@app.route("/train")
def train():
    try:
        from signLanguage.pipeline.training_pipeline import TrainPipeline
        obj = TrainPipeline()
        obj.run_pipeline()
        return jsonify({"status": "success", "message": "Training complete!"})
    except Exception as e:
        raise SignException(e, sys)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port, debug=False)
