from flask import Flask
import time
import sys

app = Flask(__name__)


if len(sys.argv) < 3:
    print(
        "Usage: python load_balancer.py <PORT> <DELAY_MS>"
    )
    sys.exit(1)


PORT = int(sys.argv[1])
DELAY = int(sys.argv[2])


@app.route("/")
def home():

    # Simulate processing delay
    time.sleep(DELAY / 1000)

    return {
        "server": PORT,
        "message": "Request processed successfully",
        "response_time_ms": DELAY
    }


@app.route("/health")
def health():

    return {
        "server": PORT,
        "status": "healthy"
    }


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=False
    )