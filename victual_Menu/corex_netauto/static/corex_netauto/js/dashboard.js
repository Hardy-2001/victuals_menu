document.addEventListener("DOMContentLoaded", () => {
    const config = window.NETAUTO_CONFIG || {};
    const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]")?.value || "";

    // 1. LIVE TOPBAR CLOCK
    const clockEl = document.getElementById("live-clock");
    function updateClock() {
        if (!clockEl) return;
        const now = new Date();
        clockEl.textContent = now.toLocaleString("en-GB", {
            day: "2-digit", month: "short", year: "numeric",
            hour: "2-digit", minute: "2-digit", second: "2-digit"
        });
    }
    updateClock();
    setInterval(updateClock, 1000);

    // 2. WHATSAPP-STYLE SLIDING SITE NOTIFICATIONS
    const toastContainer = document.getElementById("site-toast-container");

    window.showSiteNotification = function (message, type = "info") {
        if (!toastContainer) return;
        const toast = document.createElement("div");
        toast.className = `toast toast-${type}`;
        toast.innerHTML = `<span>${message}</span><button type="button" class="toast-close">✕</button>`;

        const dismiss = () => {
            toast.classList.add("toast-hiding");
            setTimeout(() => toast.remove(), 350);
        };

        toast.querySelector(".toast-close").addEventListener("click", dismiss);
        toastContainer.appendChild(toast);
        setTimeout(dismiss, 4500);
    };

    // Auto-dismiss server-rendered Django messages after 4.5s
    document.querySelectorAll("#site-toast-container .toast").forEach((t) => {
        setTimeout(() => {
            t.classList.add("toast-hiding");
            setTimeout(() => t.remove(), 350);
        }, 4500);
    });

    // 3. SPOKEN VOICE ALARM (WEB SPEECH API)
    let alarmInterval = null;
    function speakAlarm(branchName) {
        if (!("speechSynthesis" in window)) return;
        window.speechSynthesis.cancel();
        const msg = new SpeechSynthesisUtterance(`Alert! ${branchName} link is down!`);
        msg.rate = 1.0;
        window.speechSynthesis.speak(msg);
    }

    const activeVoiceCard = document.getElementById("voice-alert-widget");
    const downBranch = activeVoiceCard?.getAttribute("data-down-branch");
    if (downBranch && config.voiceEnabled) {
        speakAlarm(downBranch);
        alarmInterval = setInterval(() => speakAlarm(downBranch), 10000);
    }

    document.getElementById("btn-test-voice")?.addEventListener("click", () => {
        speakAlarm("Enugu Branch");
        window.showSiteNotification("🔊 Voice Alarm Test: Enugu link is down!", "error");
    });

    // Link Toggle / Acknowledge Buttons
    document.querySelectorAll(".btn-link-action").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const formData = new FormData();
            formData.append("link_id", btn.getAttribute("data-link-id"));
            formData.append("mode", btn.getAttribute("data-mode") || "TOGGLE");

            const resp = await fetch(config.linkToggleUrl, {
                method: "POST",
                headers: { "X-CSRFToken": csrfToken },
                body: formData,
            });
            if (resp.ok) {
                if (alarmInterval) clearInterval(alarmInterval);
                window.speechSynthesis?.cancel();
                window.location.reload();
            }
        });
    });

    // 4. GIT-STYLE DIFF COLORIZER
    function renderColoredDiff(container, rawDiff) {
        if (!container) return;
        container.innerHTML = "";
        rawDiff.split("\n").forEach((line) => {
            const span = document.createElement("span");
            span.textContent = line;
            if (line.startsWith("+")) span.className = "diff-add";
            else if (line.startsWith("-")) span.className = "diff-rem";
            container.appendChild(span);
        });
    }

    const diffBox = document.getElementById("diff-viewer-box");
    if (diffBox && diffBox.textContent.trim()) {
        renderColoredDiff(diffBox, diffBox.textContent);
    }

    // 5. AJAX AUTOMATION EXECUTOR
    const terminalEl = document.getElementById("live-terminal-output");

    async function executeAutomation(formData) {
        if (terminalEl) terminalEl.textContent = "⏳ Executing automation task...";
        try {
            const resp = await fetch(config.executeUrl, {
                method: "POST",
                headers: { "X-CSRFToken": csrfToken },
                body: formData,
            });
            const data = await resp.json();
            const tag = data.is_simulated ? "[SIMULATED LAB]" : "[LIVE DEVICE]";

            if (terminalEl) {
                terminalEl.textContent =
                    `${tag} [${data.protocol}] ${data.device_hostname} @ ${data.timestamp}\n` +
                    `------------------------------------------------------------\n` +
                    `${data.output}`;
            }
            if (data.diff && diffBox) {
                renderColoredDiff(diffBox, data.diff);
            }
            window.showSiteNotification(
                data.success ? `✅ ${data.protocol} task verified on ${data.device_hostname}` : `❌ Task failed on ${data.device_hostname}`,
                data.success ? "success" : "error"
            );
        } catch (err) {
            window.showSiteNotification(`❌ Network error: ${err}`, "error");
        }
    }

    document.querySelectorAll(".btn-quick-exec").forEach((btn) => {
        btn.addEventListener("click", () => {
            const deviceSelect = document.getElementById("active-device-select");
            if (!deviceSelect) return;
            const formData = new FormData();
            formData.append("device_id", deviceSelect.value);
            formData.append("action_type", btn.getAttribute("data-action"));
            executeAutomation(formData);
        });
    });

    document.getElementById("vlan-provision-form")?.addEventListener("submit", (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        formData.append("action_type", "PROVISION_VLAN");
        executeAutomation(formData);
    });

    // 6. CHART.JS LATENCY GRAPH
    const chartCanvas = document.getElementById("linkLatencyChart");
    if (chartCanvas && window.Chart) {
        new Chart(chartCanvas, {
            type: "line",
            data: {
                labels: ["14:30", "14:40", "14:50", "15:00", "15:10", "15:20"],
                                datasets: [
                    {
                        label: "Lagos",
                        data: [4.2, 4.5, 4.1, 4.8, 4.3, 4.2],
                        borderColor: "#22c55e",
                        backgroundColor: "rgba(34, 197, 94, 0.12)",
                        tension: 0.35,
                        fill: true,
                    },
                    {
                        label: "Abuja",
                        data: [18.1, 19.0, 17.5, 20.1, 18.8, 18.6],
                        borderColor: "#38bdf8",
                        backgroundColor: "rgba(56, 189, 248, 0.1)",
                        tension: 0.35,
                        fill: true,
                    },
                    {
                        label: "Enugu",
                        data:,
                        borderColor: "#ef4444",
                        backgroundColor: "rgba(239, 68, 68, 0.12)",
                        tension: 0.35,
                        fill: true,
                    },
                ],

            },
            options: {
                responsive: true,
                plugins: { legend: { labels: { color: "#94a3b8", font: { size: 11 } } } },
                scales: {
                    x: { ticks: { color: "#64748b" }, grid: { color: "#1e293b" } },
                    y: { ticks: { color: "#64748b" }, grid: { color: "#1e293b" } },
                },
            },
        });
    }
});
