const LOAD_BALANCER_URL = "http://localhost:9000";


// --------------------------------------------------
// Load server statistics
// --------------------------------------------------

async function loadStats() {

    try {

        const response = await fetch(
            `${LOAD_BALANCER_URL}/stats`
        );

        if (!response.ok) {
            throw new Error(
                "Failed to fetch server statistics"
            );
        }

        const data = await response.json();

        const stats = data.servers;

        updateOverview(stats);
        updateServerCards(stats);
        updateSelectionInfo(data);

    } catch (error) {

        console.error(
            "Dashboard error:",
            error
        );

        const container =
            document.getElementById(
                "server-container"
            );

        if (container) {

            container.innerHTML = `
                <div class="server-card">
                    <h3>
                        Unable to connect to Load Balancer
                    </h3>

                    <p>
                        Make sure the Flask load balancer
                        is running on port 9000.
                    </p>
                </div>
            `;
        }
    }
}


// --------------------------------------------------
// Send request through load balancer
// --------------------------------------------------

async function sendRequest() {

    const button =
        document.getElementById(
            "send-request-btn"
        );

    const result =
        document.getElementById(
            "request-result"
        );

    try {

        if (button) {
            button.disabled = true;
            button.textContent = "Sending...";
        }

        const response = await fetch(
            `${LOAD_BALANCER_URL}/`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.message ||
                "Request failed"
            );
        }

        if (result) {

            result.innerHTML = `
                <strong>Request successful</strong><br>
                Server:
                ${data.selected_server}<br>
                Strategy:
                ${data.selection_strategy}<br>
                Latency:
                ${data.latency_ms} ms
            `;
        }

        await loadStats();

    } catch (error) {

        console.error(
            "Request error:",
            error
        );

        if (result) {

            result.innerHTML = `
                <strong>Request failed</strong><br>
                ${error.message}
            `;
        }

    } finally {

        if (button) {

            button.disabled = false;
            button.textContent =
                "Send Request";
        }
    }
}


// --------------------------------------------------
// Overview statistics
// --------------------------------------------------

function updateOverview(stats) {

    const servers =
        Object.values(stats);

    const totalServers =
        servers.length;

    const healthyServers =
        servers.filter(
            server => server.healthy
        ).length;

    const totalRequests =
        servers.reduce(
            (total, server) =>
                total + server.requests,
            0
        );

    const totalFailures =
        servers.reduce(
            (total, server) =>
                total + server.failures,
            0
        );


    const totalServersElement =
        document.getElementById(
            "total-servers"
        );

    const healthyServersElement =
        document.getElementById(
            "healthy-servers"
        );

    const totalRequestsElement =
        document.getElementById(
            "total-requests"
        );

    const failedRequestsElement =
        document.getElementById(
            "failed-requests"
        );


    if (totalServersElement) {
        totalServersElement.textContent =
            totalServers;
    }

    if (healthyServersElement) {
        healthyServersElement.textContent =
            healthyServers;
    }

    if (totalRequestsElement) {
        totalRequestsElement.textContent =
            totalRequests;
    }

    if (failedRequestsElement) {
        failedRequestsElement.textContent =
            totalFailures;
    }
}


// --------------------------------------------------
// Server cards
// --------------------------------------------------

function updateServerCards(stats) {

    const container =
        document.getElementById(
            "server-container"
        );

    if (!container) {
        return;
    }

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


            const card =
                document.createElement(
                    "div"
                );


            card.className =
                "server-card";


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


// --------------------------------------------------
// Last selection information
// --------------------------------------------------

function updateSelectionInfo(data) {

    const selectedServer =
        data.last_selected_server;


    const strategy =
        data.selection_strategy;


    const selectedElement =
        document.getElementById(
            "selected-server"
        );


    const strategyElement =
        document.getElementById(
            "selection-strategy"
        );


    if (selectedElement) {

        if (selectedServer) {

            const port =
                selectedServer
                    .split(":")
                    .pop();

            selectedElement.textContent =
                `Server ${port}`;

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


// --------------------------------------------------
// Create request controls if they don't exist
// --------------------------------------------------

function createRequestControls() {

    const existingButton =
        document.getElementById(
            "send-request-btn"
        );

    if (existingButton) {
        return;
    }


    const container =
        document.getElementById(
            "server-container"
        );

    if (!container) {
        return;
    }


    const controls =
        document.createElement(
            "div"
        );


    controls.className =
        "request-controls";


    controls.innerHTML = `

        <button
            id="send-request-btn"
            type="button"
        >
            Send Request
        </button>

        <div
            id="request-result"
            class="request-result"
        >
            Click "Send Request" to test
            the intelligent load balancer.
        </div>
    `;


    container.parentNode.insertBefore(
        controls,
        container
    );


    document
        .getElementById(
            "send-request-btn"
        )
        .addEventListener(
            "click",
            sendRequest
        );
}


// --------------------------------------------------
// Initial setup
// --------------------------------------------------

createRequestControls();

loadStats();


// Refresh statistics every 2 seconds

setInterval(
    loadStats,
    2000
);