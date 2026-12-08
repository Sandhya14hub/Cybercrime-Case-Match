
from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return "CyberShield Backend is Running!"

@app.route("/api/status")
def status():
    return jsonify({
        "project": "Cybercrime Complaint Analysis and Case Match",
        "status": "Backend Running Successfully"
    })

if __name__ == "__main__":
    app.run(debug=True)
