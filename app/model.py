# =============================================================================
# app/model.py
# Model Loading & Prediction Logic
# =============================================================================

import os
import numpy as np
import tensorflow as tf
from PIL import Image


def load_model(model_path: str):
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"Model file not found at: {model_path}\n"
            "Place wasteeye_final_model.keras in the project root folder."
        )
    print(f"[WasteEye] Loading model from: {model_path}")
    model = tf.keras.models.load_model(model_path)
    print("[WasteEye] Model loaded successfully.")
    return model


def preprocess_image(image_path: str, image_size: tuple) -> np.ndarray:
    img = Image.open(image_path).convert('RGB')
    img = img.resize(image_size)
    img_array = np.array(img) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    return img_array


def predict(model, image_path: str, class_names: list, image_size: tuple) -> dict:
    img_array     = preprocess_image(image_path, image_size)
    probabilities = model.predict(img_array, verbose=0)[0]
    predicted_index = int(np.argmax(probabilities))
    predicted_class = class_names[predicted_index]
    confidence      = float(probabilities[predicted_index]) * 100
    all_scores = {
        name: round(float(prob) * 100, 2)
        for name, prob in zip(class_names, probabilities)
    }
    return {
        'predicted_class': predicted_class,
        'confidence':      round(confidence, 2),
        'all_scores':      all_scores
    }