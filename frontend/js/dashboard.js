const LOAD_BALANCER_URL = "http://localhost:9000";

async function loadStats() {
    try {
        const response = await fetch(`${LOAD_BALANCER_URL}/stats`);

        if (!response.ok) {
            throw new Error("Failed to fetch server statistics");
        }

        const data = await response.json();

        // New backend structure
        const stats = data.servers;

        updateOverview(stats);
        updateServerCards(stats);
        updateSelectionInfo(data);

    } catch (error) {
        console.error("Dashboard error:", error);

        document.getElementById("server-container").innerHTML = `
            <div class="server-card">
                <h3>Unable to connect to Load Balancer</h3>
                <p>Make sure the Flask load balancer is running on port 9000.</p>
            </div>
        `;
    }
}


function updateOverview(stats) {

    const servers = Object.values(stats);

    const totalServers = servers.length;

    const healthyServers = servers.filter(
        server => server.healthy
    ).length;

    const totalRequests = servers.reduce(
        (total, server) => total + server.requests,
        0
    );

    const totalFailures = servers.reduce(
        (total, server) => total + server.failures,
        0
    );

    document.getElementById("total-servers").textContent =
        totalServers;

    document.getElementById("healthy-servers").textContent =
        healthyServers;

    document.getElementById("total-requests").textContent =
        totalRequests;

    document.getElementById("failed-requests").textContent =
        totalFailures;
}


function updateServerCards(stats) {

    const container =
        document.getElementById("server-container");

    container.innerHTML = "";

    Object.entries(stats).forEach(
        ([serverUrl, server]) => {

            const serverPort =
                serverUrl.split(":").pop();

            const statusClass =
                server.healthy
                    ? "healthy"
                    : "unhealthy";

            const statusText =
                server.healthy
                    ? "HEALTHY"
                    : "UNHEALTHY";

            const averageLatency =
                server.average_latency_ms !== null
                    ? `${server.average_latency_ms} ms`
                    : "No data";

            const card = document.createElement("div");

            card.className = "server-card";

            card.innerHTML = `
                <div class="server-header">

                    <div class="server-name">
                        Server ${serverPort}
                    </div>

                    <div class="status ${statusClass}">
                        ${statusText}
                    </div>

                </div>

                <div class="server-info">

                    <div class="info-row">
                        <span class="info-label">
                            Average Latency
                        </span>

                        <span class="info-value">
                            ${averageLatency}
                        </span>
                    </div>

                    <div class="info-row">
                        <span class="info-label">
                            Requests
                        </span>

                        <span class="info-value">
                            ${server.requests}
                        </span>
                    </div>

                    <div class="info-row">
                        <span class="info-label">
                            Failures
                        </span>

                        <span class="info-value">
                            ${server.failures}
                        </span>
                    </div>

                    <div class="info-row">
                        <span class="info-label">
                            Recent Measurements
                        </span>

                        <span class="info-value">
                            ${server.latency_history.length}
                        </span>
                    </div>

                </div>
            `;

            container.appendChild(card);
        }
    );
}


function updateSelectionInfo(data) {

    const selectedServer =
        data.last_selected_server;

    const strategy =
        data.selection_strategy;

    const selectedElement =
        document.getElementById("selected-server");

    const strategyElement =
        document.getElementById("selection-strategy");

    if (selectedElement) {

        if (selectedServer) {
            selectedElement.textContent =
                selectedServer;
        } else {
            selectedElement.textContent =
                "Waiting for request...";
        }
    }

    if (strategyElement) {
        strategyElement.textContent =
            strategy
                ? strategy.toUpperCase()
                : "ADAPTIVE";
    }
}


// Load immediately
loadStats();


// Refresh dashboard every 2 seconds
setInterval(loadStats, 2000);