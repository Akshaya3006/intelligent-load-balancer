from flask import Flask, jsonify
from flask_cors import CORS
import requests
import time
from collections import deque
import os

app = Flask(__name__)
CORS(app)

# Local URLs are used by default.
# For deployment, set SERVER_1_URL, SERVER_2_URL and SERVER_3_URL
# as environment variables on your hosting platform.

SERVERS = [
    os.environ.get("SERVER_1_URL", "http://127.0.0.1:8001"),
    os.environ.get("SERVER_2_URL", "http://127.0.0.1:8002"),
    os.environ.get("SERVER_3_URL", "http://127.0.0.1:8003")
]

WINDOW_SIZE = 5
HEALTH_TIMEOUT = 2

latency_history = {
    server: deque(maxlen=WINDOW_SIZE)
    for server in SERVERS
}

request_count = {
    server: 0
    for server in SERVERS
}

server_health = {
    server: True
    for server in SERVERS
}

failure_count = {
    server: 0
    for server in SERVERS
}

last_selected_server = None


def check_server_health(server):
    """Check whether a backend server is healthy."""

    try:
        response = requests.get(
            server + "/health",
            timeout=HEALTH_TIMEOUT
        )

        if response.status_code == 200:
            server_health[server] = True
            failure_count[server] = 0
            return True

    except requests.RequestException:
        pass

    server_health[server] = False
    failure_count[server] += 1

    return False


def get_available_servers():
    """Return currently healthy servers."""

    available = []

    for server in SERVERS:
        if check_server_health(server):
            available.append(server)

    return available


@app.route("/")
def load_balance():

    global last_selected_server

    available_servers = get_available_servers()

    if not available_servers:
        return jsonify({
            "status": "failed",
            "message": "No healthy backend servers available"
        }), 503

    # Servers that already have latency measurements
    measured_servers = [
        server
        for server in available_servers
        if len(latency_history[server]) > 0
    ]

    # Servers that have never been tested
    untested_servers = [
        server
        for server in available_servers
        if len(latency_history[server]) == 0
    ]

    # Test each server at least once
    if untested_servers:
        server = untested_servers[0]

    # Then choose the server with the lowest
    # recent average latency
    elif measured_servers:
        server = min(
            measured_servers,
            key=lambda s: (
                sum(latency_history[s])
                / len(latency_history[s])
            )
        )

    else:
        server = available_servers[0]

    last_selected_server = server

    start_time = time.time()

    try:
        response = requests.get(
            server,
            timeout=5
        )

        end_time = time.time()

        latency = (end_time - start_time) * 1000

        latency_history[server].append(latency)
        request_count[server] += 1

        server_health[server] = True
        failure_count[server] = 0

        average_latency = (
            sum(latency_history[server])
            / len(latency_history[server])
        )

        return jsonify({
            "selected_server": server,
            "selection_strategy": "adaptive",
            "status": "success",
            "latency_ms": round(latency, 2),
            "average_latency_ms": round(
                average_latency,
                2
            ),
            "response": response.json()
        })

    except requests.RequestException as e:

        server_health[server] = False
        failure_count[server] += 1

        # Failover to another healthy server
        backup_servers = [
            s
            for s in available_servers
            if s != server
        ]

        for backup in backup_servers:

            try:
                start_time = time.time()

                response = requests.get(
                    backup,
                    timeout=5
                )

                end_time = time.time()

                latency = (
                    end_time - start_time
                ) * 1000

                latency_history[backup].append(latency)
                request_count[backup] += 1

                server_health[backup] = True
                failure_count[backup] = 0

                last_selected_server = backup

                average_latency = (
                    sum(latency_history[backup])
                    / len(latency_history[backup])
                )

                return jsonify({
                    "selected_server": backup,
                    "original_server": server,
                    "selection_strategy": "failover",
                    "status": "success",
                    "latency_ms": round(
                        latency,
                        2
                    ),
                    "average_latency_ms": round(
                        average_latency,
                        2
                    ),
                    "response": response.json()
                })

            except requests.RequestException:
                server_health[backup] = False
                failure_count[backup] += 1

        return jsonify({
            "selected_server": server,
            "selection_strategy": "adaptive",
            "status": "failed",
            "message": "All available servers failed",
            "error": str(e)
        }), 503


@app.route("/stats")
def stats():

    server_stats = {}

    for server in SERVERS:

        history = list(latency_history[server])

        if history:
            average_latency = (
                sum(history) / len(history)
            )
        else:
            average_latency = None

        server_stats[server] = {
            "healthy": server_health[server],
            "requests": request_count[server],
            "failures": failure_count[server],
            "latency_history": [
                round(value, 2)
                for value in history
            ],
            "average_latency_ms": (
                round(average_latency, 2)
                if average_latency is not None
                else None
            )
        }

    return jsonify({
        "servers": server_stats,
        "last_selected_server": last_selected_server,
        "selection_strategy": "adaptive"
    })


@app.route("/health")
def health():

    return jsonify({
        "status": "healthy",
        "service": "intelligent-load-balancer"
    })


if __name__ == "__main__":

    port = int(
        os.environ.get("PORT", 9000)
    )

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )