from flask import Flask, jsonify
from flask_cors import CORS
import requests
import time
import os
from collections import deque

app = Flask(__name__)
CORS(app)

SERVERS = [
    os.getenv("SERVER_1_URL", "http://127.0.0.1:8001"),
    os.getenv("SERVER_2_URL", "http://127.0.0.1:8002"),
    os.getenv("SERVER_3_URL", "http://127.0.0.1:8003")
]

WINDOW_SIZE = 5
HEALTH_TIMEOUT = 1

latency_history = {
    server: deque(maxlen=WINDOW_SIZE)
    for server in SERVERS
}

request_count = {
    server: 0
    for server in SERVERS
}

server_health = {
    server: False
    for server in SERVERS
}

failure_count = {
    server: 0
    for server in SERVERS
}

last_selected_server = None
last_selection_strategy = "adaptive"


def check_server_health(server):
    """Check whether a backend server is reachable."""

    try:
        response = requests.get(
            server,
            timeout=HEALTH_TIMEOUT
        )

        if response.status_code == 200:
            server_health[server] = True
            return True

    except requests.RequestException:
        pass

    server_health[server] = False
    return False


def get_available_servers():
    """Return currently healthy backend servers."""

    available = []

    for server in SERVERS:
        if check_server_health(server):
            available.append(server)

    return available


def select_server(available_servers):
    """
    Select a server using adaptive latency-based routing.
    """

    measured_servers = [
        server
        for server in available_servers
        if len(latency_history[server]) > 0
    ]

    untested_servers = [
        server
        for server in available_servers
        if len(latency_history[server]) == 0
    ]

    # Give every server an initial chance
    if untested_servers:
        return untested_servers[0], "exploration"

    # Choose server with lowest recent average latency
    if measured_servers:

        selected = min(
            measured_servers,
            key=lambda server: (
                sum(latency_history[server])
                / len(latency_history[server])
            )
        )

        return selected, "adaptive"

    return available_servers[0], "adaptive"


def send_request(server):
    """Send request to a backend server and measure latency."""

    start_time = time.time()

    response = requests.get(
        server,
        timeout=5
    )

    end_time = time.time()

    latency = (end_time - start_time) * 1000

    return response, latency


@app.route("/")
def load_balance():

    global last_selected_server
    global last_selection_strategy

    available_servers = get_available_servers()

    if not available_servers:

        return jsonify({
            "status": "failed",
            "message": "No healthy backend servers available"
        }), 503

    server, strategy = select_server(
        available_servers
    )

    last_selected_server = server
    last_selection_strategy = strategy

    try:

        response, latency = send_request(server)

        latency_history[server].append(latency)
        request_count[server] += 1

        server_health[server] = True

        average_latency = (
            sum(latency_history[server])
            / len(latency_history[server])
        )

        return jsonify({
            "status": "success",
            "selected_server": server,
            "selection_strategy": strategy,
            "latency_ms": round(latency, 2),
            "average_latency_ms": round(
                average_latency,
                2
            ),
            "response": response.json()
        })

    except requests.RequestException as error:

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

                response, latency = send_request(
                    backup
                )

                latency_history[backup].append(
                    latency
                )

                request_count[backup] += 1
                server_health[backup] = True

                last_selected_server = backup
                last_selection_strategy = "failover"

                average_latency = (
                    sum(latency_history[backup])
                    / len(latency_history[backup])
                )

                return jsonify({
                    "status": "success",
                    "selected_server": backup,
                    "original_server": server,
                    "selection_strategy": "failover",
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
            "status": "failed",
            "message": "All backend servers failed",
            "error": str(error)
        }), 503


@app.route("/stats")
def stats():

    server_stats = {}

    for server in SERVERS:

        history = list(
            latency_history[server]
        )

        average_latency = (
            sum(history) / len(history)
            if history
            else None
        )

        server_stats[server] = {
            "healthy": server_health[server],
            "requests": request_count[server],
            "failures": failure_count[server],
            "latency_history": [
                round(value, 2)
                for value in history
            ],
            "average_latency_ms": (
                round(
                    average_latency,
                    2
                )
                if average_latency is not None
                else None
            )
        }

    return jsonify({
        "servers": server_stats,
        "last_selected_server": last_selected_server,
        "selection_strategy": last_selection_strategy
    })


@app.route("/health")
def health():

    available_servers = get_available_servers()

    return jsonify({
        "status": "healthy",
        "load_balancer": True,
        "healthy_servers": len(
            available_servers
        ),
        "total_servers": len(SERVERS)
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=9000,
        debug=True
    )