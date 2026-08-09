from flask import Flask, jsonify
import sys
import time
import os

app = Flask(__name__)

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8001))
RESPONSE_TIME = int(sys.argv[2]) if len(sys.argv) > 2 else 100


@app.route("/")
def home():
    time.sleep(RESPONSE_TIME / 1000)

    return jsonify({
        "message": "Request processed successfully",
        "response_time_ms": RESPONSE_TIME,
        "server": PORT
    })


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy"
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=False
    )