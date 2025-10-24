import os
import joblib

base_dir = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(os.path.dirname(base_dir), 'models', 'health_model.pkl')
model = joblib.load(model_path)

def predict_health(data):
    score = model.predict([data])[0]
    return score, "Model explanation here with key contributing factors."
