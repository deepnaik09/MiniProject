from flask import Flask, request, jsonify
from app import inference

app = Flask(__name__)

@app.route('/predict', methods=['POST'])
def predict():
    input_data = request.json
    score, explanation = inference.predict_health(input_data)
    return jsonify({"score": score, "explanation": explanation})

if __name__ == "__main__":
    app.run(debug=True)
