/**
 * =========================================================================
 * 🛎️ BELMEDICARE HMS: RECEPTION & CASHIER COMMAND HUB CONTROLLER
 * =========================================================================
 */

document.addEventListener("DOMContentLoaded", function () {
    console.log("Belmedicare Reception Command Hub initialized.");
});

/**
 * Dispatches a front-desk alert/notice to clinical units in real time
 */
function sendReceptionQuickAlert(form) {
    const targetSelect = document.getElementById("reception-msg-target");
    const prioritySelect = document.getElementById("reception-msg-priority");
    const bodyInput = document.getElementById("reception-msg-body");
    const feedContainer = document.getElementById("reception-msg-feed");

    if (!targetSelect || !prioritySelect || !bodyInput || !feedContainer) {
        return;
    }

    const targetUnit = targetSelect.value;
    const priorityLevel = prioritySelect.value;
    const messageText = bodyInput.value.trim();

    if (!messageText) {
        bodyInput.focus();
        return;
    }

    const emptyPlaceholder = document.getElementById("reception-msg-empty");
    if (emptyPlaceholder) {
        emptyPlaceholder.remove();
    }

    const isUrgent = priorityLevel === "Urgent";
    const accentColor = isUrgent ? "#ef4444" : "#2563eb";
    const badgeBg = isUrgent ? "#fef2f2" : "#eff6ff";

    const alertCard = document.createElement("div");
    alertCard.style.cssText = `
        background: #f8fafc;
        border-left: 3.5px solid ${accentColor};
        border-top: 1px solid #e2e8f0;
        border-right: 1px solid #e2e8f0;
        border-bottom: 1px solid #e2e8f0;
        padding: 10px 12px;
        border-radius: 8px;
        font-size: 12.5px;
        color: #1e293b;
    `;

    const headerRow = document.createElement("div");
    headerRow.style.cssText = `
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-weight: 700;
        font-size: 11px;
        color: ${accentColor};
        margin-bottom: 4px;
    `;
    headerRow.innerHTML = `
        <span>${targetUnit}</span>
        <span style="background: ${badgeBg}; padding: 2px 7px; border-radius: 999px;">${priorityLevel} &bull; Just Now</span>
    `;

    const messageBody = document.createElement("div");
    messageBody.style.lineHeight = "1.45";
    messageBody.textContent = messageText;

    alertCard.appendChild(headerRow);
    alertCard.appendChild(messageBody);

    feedContainer.prepend(alertCard);
    bodyInput.value = "";
}
