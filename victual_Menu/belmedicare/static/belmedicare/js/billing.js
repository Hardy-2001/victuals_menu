/**
 * =========================================================================
 * BELMEDICARE HMS: BILLING & MULTI-CARD RECEIPT MERGE CONTROLLER
 * =========================================================================
 */

let activeStatusFilter = "unpaid";
let currentConsolidatedItems = [];

document.addEventListener("DOMContentLoaded", function () {
    updateSelectedCheckboxCounter();
    filterBillingCards();
});

function setBillingStatusFilter(status, btnEl) {
    activeStatusFilter = status;

    document.querySelectorAll(".bill-filter-tab").forEach((tab) => {
        tab.style.background = "transparent";
        tab.style.color = "#64748b";
        tab.style.fontWeight = "700";
        tab.style.boxShadow = "none";
    });

    if (btnEl) {
        btnEl.style.background = "#ffffff";
        btnEl.style.color = "#0f172a";
        btnEl.style.fontWeight = "800";
        btnEl.style.boxShadow = "0 1px 3px rgba(0,0,0,0.08)";
    }

    filterBillingCards();
}

function filterBillingCards() {
    const query = (document.getElementById("billing-search-input")?.value || "").toLowerCase().trim();
    const cards = document.querySelectorAll(".billing-queue-card");
    let visibleCount = 0;

    cards.forEach((card) => {
        const cardStatus = card.getAttribute("data-status") || "";
        const searchBlob = card.getAttribute("data-search") || "";

        const matchesStatus = activeStatusFilter === "all" || cardStatus === activeStatusFilter;
        const matchesQuery = !query || searchBlob.includes(query);

        if (matchesStatus && matchesQuery) {
            card.style.display = "flex";
            visibleCount++;
        } else {
            card.style.display = "none";
        }
    });

    const countBadge = document.getElementById("billing-queue-visible-count");
    if (countBadge) {
        countBadge.textContent = `${visibleCount} Bill${visibleCount === 1 ? "" : "s"}`;
    }
}

function handleBillingCheckboxChange(checkboxEl) {
    const checkedBoxes = Array.from(document.querySelectorAll(".billing-card-checkbox:checked"));

    if (checkedBoxes.length > 1) {
        const firstBox = checkedBoxes.at(0);
        const firstFolder = firstBox ? firstBox.getAttribute("data-folder-number") : "";
        const currentFolder = checkboxEl.getAttribute("data-folder-number");

        if (firstFolder && firstFolder !== currentFolder) {
            checkboxEl.checked = false;
            alert("You can only merge bill cards belonging to the SAME patient (matching Folder ID).");
            return;
        }
    }

    updateSelectedCheckboxCounter();
}

function updateSelectedCheckboxCounter() {
    const count = document.querySelectorAll(".billing-card-checkbox:checked").length;
    const counterSpan = document.getElementById("selected-checkbox-counter");
    if (counterSpan) {
        counterSpan.textContent = count;
    }
}

function resetQueueCardHighlights() {
    document.querySelectorAll(".billing-queue-card").forEach((c) => {
        const cat = c.getAttribute("data-category");
        if (cat === "lab") {
            c.style.borderColor = "#fca5a5";
            c.style.background = "#fef2f2";
        } else if (cat === "radiography") {
            c.style.borderColor = "#86efac";
            c.style.background = "#f0fdf4";
        } else {
            c.style.borderColor = "#cbd5e1";
            c.style.background = "#ffffff";
        }
    });
}

function deleteSingleBillCard(invoiceId) {
    if (!invoiceId) return;
    const inputEl = document.getElementById("delete-single-invoice-id-input");
    const formEl = document.getElementById("delete-single-bill-form");
    if (inputEl && formEl) {
        inputEl.value = invoiceId;
        formEl.submit();
    }
}

function extractBillingCardObject(cardEl) {
    const desc = cardEl.getAttribute("data-service-description") || "Clinical Service";
    let cat = cardEl.getAttribute("data-category") || "front_desk";
    if (/^radiography:/i.test(desc)) cat = "radiography";
    else if (/^lab:/i.test(desc)) cat = "lab";
    else if (/^pharmacy:/i.test(desc)) cat = "pharmacy";

    return {
        invoice_id: cardEl.getAttribute("data-invoice-id"),
        patient_id: cardEl.getAttribute("data-patient-id"),
        patient_name: cardEl.getAttribute("data-patient-name") || "Patient",
        folder_number: cardEl.getAttribute("data-folder-number") || "N/A",
        age: cardEl.getAttribute("data-age") || "N/A",
        gender: cardEl.getAttribute("data-gender") || "N/A",
        visit_date: cardEl.getAttribute("data-visit-date") || "Today",
        is_hmo: cardEl.getAttribute("data-is-hmo") === "true",
        hmo_label: cardEl.getAttribute("data-hmo-label") || "Private",
        doctor_name: cardEl.getAttribute("data-doctor-name") || "Duty Physician",
        service_description: desc,
        category: cat,
        amount: parseFloat(cardEl.getAttribute("data-amount")) || 0,
        invoice_state: cardEl.getAttribute("data-status") || "unpaid"
    };
}


function selectSingleBillingCard(cardEl) {
    resetQueueCardHighlights();
    cardEl.style.borderColor = "#2563eb";
    cardEl.style.background = "#eff6ff";

    const itemData = extractBillingCardObject(cardEl);
    renderConsolidatedBillingDetail([itemData]);
}

function generateCombinedReceiptFromCheckboxes() {
    const checkedBoxes = Array.from(document.querySelectorAll(".billing-card-checkbox:checked"));

    if (checkedBoxes.length === 0) {
        alert("Please tick at least one bill card checkbox on the left to generate a receipt.");
        return;
    }

    resetQueueCardHighlights();
    const mergedItems = [];

    checkedBoxes.forEach((box) => {
        const parentCard = box.closest(".billing-queue-card");
        if (parentCard) {
            parentCard.style.borderColor = "#2563eb";
            parentCard.style.background = "#eff6ff";
            mergedItems.push(extractBillingCardObject(parentCard));
        }
    });

    if (mergedItems.length > 0) {
        renderConsolidatedBillingDetail(mergedItems);
    }
}

function renderConsolidatedBillingDetail(itemsList) {
    currentConsolidatedItems = itemsList;
    const primary = itemsList.at(0);
    if (!primary) return;

    document.getElementById("billing-detail-empty-state").style.display = "none";
    document.getElementById("billing-detail-workspace").style.display = "block";

    document.getElementById("detail-patient-name").textContent = primary.patient_name;
    document.getElementById("detail-folder-id").textContent = `${primary.folder_number} \u2022 ${itemsList.length} Linked Bill${itemsList.length > 1 ? "s" : ""}`;
    document.getElementById("detail-age-sex").textContent = `${primary.age || "N/A"} yrs / ${primary.gender || "N/A"}`;
    document.getElementById("detail-visit-date").textContent = primary.visit_date;
    document.getElementById("detail-hmo-status").textContent = primary.hmo_label;
    document.getElementById("detail-doctor-name").textContent = primary.doctor_name;

    const feePatientInput = document.getElementById("fee-form-patient-id");
    if (feePatientInput) {
        feePatientInput.value = primary.patient_id;
    }

    const allInvoiceIds = itemsList.map((x) => x.invoice_id).join(",");
    document.getElementById("mark-paid-invoice-ids").value = allInvoiceIds;
    document.getElementById("mark-unpaid-invoice-ids").value = allInvoiceIds;

    const allPaid = itemsList.every((x) => x.invoice_state === "paid");
    const badgeEl = document.getElementById("detail-payment-badge");
    if (allPaid) {
        badgeEl.textContent = "PAID";
        badgeEl.style.background = "#dcfce7";
        badgeEl.style.color = "#15803d";
    } else {
        badgeEl.textContent = "UNPAID";
        badgeEl.style.background = "#fee2e2";
        badgeEl.style.color = "#b91c1c";
    }

    const frontDeskItems = itemsList.filter((x) => x.category === "front_desk");
    const labItems = itemsList.filter((x) => x.category === "lab");
    const pharmItems = itemsList.filter((x) => x.category === "pharmacy");
    const radItems = itemsList.filter((x) => x.category === "radiography");

    const breakdownContainer = document.getElementById("detail-breakdown-items");
    breakdownContainer.innerHTML = "";
    let subtotal = 0;

    frontDeskItems.forEach((fd) => {
        const amt = parseFloat(fd.amount) || 0;
        subtotal += amt;
        const cleanTitle = fd.service_description.replace(/^(Front Desk|Ward & Emergency):\s*/i, "");
        const row = document.createElement("div");
        row.style.cssText = "display: flex; justify-content: space-between; align-items: center; padding: 8px 10px; border-radius: 8px; background: #eff6ff; border: 1px solid #bfdbfe; font-size: 13.5px;";
        row.innerHTML = `<span style="font-weight: 800; color: #1e40af;">${cleanTitle}</span><span style="font-weight: 800; color: #0f172a;">&#8358;${amt.toLocaleString()}</span>`;
        breakdownContainer.appendChild(row);
    });
        if (labItems.length > 0) {
        const labTotal = labItems.reduce((acc, item) => acc + (parseFloat(item.amount) || 0), 0);
        subtotal += labTotal;
        const labDetails = labItems.map((item) => item.service_description.replace(/^Lab:\s*/i, "")).join(" \u2022 ");
        const labBlock = document.createElement("div");
        labBlock.style.cssText = "padding: 9px 10px; border-radius: 8px; background: #fef2f2; border: 1px solid #fecaca;";
        labBlock.innerHTML = `<div style="display: flex; justify-content: space-between; align-items: center; font-size: 13.5px;"><span style="font-weight: 800; color: #991b1b;">Lab Tests</span><span style="font-weight: 800; color: #0f172a;">&#8358;${labTotal.toLocaleString()}</span></div><div style="font-size: 11.5px; color: #64748b; margin-top: 4px; line-height: 1.4;">&bull; ${labDetails}</div>`;
        breakdownContainer.appendChild(labBlock);
    }

    if (pharmItems.length > 0) {
        const pharmTotal = pharmItems.reduce((acc, item) => acc + (parseFloat(item.amount) || 0), 0);
        subtotal += pharmTotal;
        const pharmDetails = pharmItems.map((item) => item.service_description.replace(/^Pharmacy:\s*/i, "")).join(" \u2022 ");
        const pharmBlock = document.createElement("div");
        pharmBlock.style.cssText = "padding: 9px 10px; border-radius: 8px; background: #f8fafc; border: 1px solid #e2e8f0;";
        pharmBlock.innerHTML = `<div style="display: flex; justify-content: space-between; align-items: center; font-size: 13.5px;"><span style="font-weight: 800; color: #0f172a;">Pharmacy Drugs</span><span style="font-weight: 800; color: #0f172a;">&#8358;${pharmTotal.toLocaleString()}</span></div><div style="font-size: 11.5px; color: #64748b; margin-top: 4px; line-height: 1.4;">&bull; ${pharmDetails}</div>`;
        breakdownContainer.appendChild(pharmBlock);
    }

    if (radItems.length > 0) {
        const radTotal = radItems.reduce((acc, item) => acc + (parseFloat(item.amount) || 0), 0);
        subtotal += radTotal;
        const radDetails = radItems.map((item) => item.service_description.replace(/^Radiography:\s*/i, "")).join(" \u2022 ");
        const radBlock = document.createElement("div");
        radBlock.style.cssText = "padding: 9px 10px; border-radius: 8px; background: #f0f9ff; border: 1px solid #bae6fd;";
        radBlock.innerHTML = `<div style="display: flex; justify-content: space-between; align-items: center; font-size: 13.5px;"><span style="font-weight: 800; color: #0369a1;">Radiography &amp; Scans</span><span style="font-weight: 800; color: #0f172a;">&#8358;${radTotal.toLocaleString()}</span></div><div style="font-size: 11.5px; color: #64748b; margin-top: 4px; line-height: 1.4;">&bull; ${radDetails}</div>`;
        breakdownContainer.appendChild(radBlock);
    }

    const hmoDiscountRow = document.getElementById("detail-hmo-discount-row");
    let discountAmount = 0;
    if (primary.is_hmo) {
        discountAmount = subtotal;
        hmoDiscountRow.style.display = "flex";
        document.getElementById("detail-hmo-discount-amount").textContent = `-\u20A6${discountAmount.toLocaleString()}`;
    } else {
        hmoDiscountRow.style.display = "none";
    }

    const grandTotal = Math.max(0, subtotal - discountAmount);
    document.getElementById("detail-subtotal-amount").textContent = `\u20A6${subtotal.toLocaleString()}`;
    document.getElementById("detail-grand-total-amount").textContent = `\u20A6${grandTotal.toLocaleString()}`;
}

function printConsolidatedPatientReceipt() {
    if (!currentConsolidatedItems || currentConsolidatedItems.length === 0) {
        alert("Please select or merge a patient bill first before printing.");
        return;
    }

    const isFr = (localStorage.getItem("corex_hms_lang") === "fr");
    const currPrefix = isFr ? "FCFA " : "&#8358;";
    const primary = currentConsolidatedItems.at(0);
    const allPaid = currentConsolidatedItems.every((x) => x.invoice_state === "paid");

    const dateParts = (primary.visit_date || "").split("\u2022").map((s) => s.trim());
    const dateStr = dateParts[0] || new Date().toLocaleDateString();
    const timeStr = dateParts[1] || new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });


    const sections = [
        { key: "front_desk", title: isFr ? "Service : Urgences & Hospitalisation" : "Section: Ward & Emergency", prefixRe: /^(Front Desk|Ward & Emergency):\s*/i },
        { key: "radiography", title: isFr ? "Service : Radiographie" : "Section: Radiography", prefixRe: /^Radiography:\s*/i },
        { key: "lab", title: isFr ? "Service : Laboratoire" : "Section: Lab", prefixRe: /^Lab:\s*/i },
        { key: "pharmacy", title: isFr ? "Service : Pharmacie" : "Section: Pharmacy", prefixRe: /^Pharmacy:\s*/i }
    ];

    let grandSubtotal = 0;
    let sectionsHtml = "";

    sections.forEach((sec) => {
        const matched = currentConsolidatedItems.filter((x) => x.category === sec.key);
        if (matched.length === 0) return;

        let sectionSubtotal = 0;
        let lineItems = [];

        matched.forEach((item) => {
            const amt = parseFloat(item.amount) || 0;
            sectionSubtotal += amt;
            const cleanBody = item.service_description.replace(sec.prefixRe, "").trim();
            const subParts = cleanBody.split("\u2022").map((s) => s.trim()).filter(Boolean);

            subParts.forEach((sub) => {
                const dashIdx = sub.lastIndexOf(" - ");
                if (dashIdx !== -1) {
                    const label = sub.substring(0, dashIdx).trim();
                    const priceRaw = sub.substring(dashIdx + 3).replace(/[^\d.]/g, "");
                    const price = parseFloat(priceRaw) || 0;
                    lineItems.push({ label, price });
                } else {
                    lineItems.push({ label: sub, price: subParts.length === 1 ? amt : 0 });
                }
            });
        });

        grandSubtotal += sectionSubtotal;

        const rowsHtml = lineItems.map((li) => `
            <div style="display: flex; justify-content: space-between; align-items: baseline; padding: 3px 0; font-size: 13px; color: #1e293b;">
                <span style="text-transform: capitalize;">${li.label}</span>
                <span style="font-weight: 600; color: #0f172a;">${currPrefix}${li.price.toLocaleString()}</span>
            </div>
        `).join("");

        const subtotalRowHtml = lineItems.length > 1 ? `
            <div style="display: flex; justify-content: space-between; align-items: baseline; padding-top: 4px; margin-top: 2px; font-size: 13.5px; font-weight: 800; color: #0f172a;">
                <span>${isFr ? "Sous-total" : "Subtotal"}</span>
                <span>${currPrefix}${sectionSubtotal.toLocaleString()}</span>
            </div>
        ` : "";

        sectionsHtml += `
            <div style="border-bottom: 1.5px solid #cbd5e1; padding: 10px 0;">
                <div style="font-size: 13.5px; font-weight: 800; color: #0f172a; margin-bottom: 4px;">
                    ${sec.title}
                </div>
                ${rowsHtml}
                ${subtotalRowHtml}
            </div>
        `;
    });

    const discount = primary.is_hmo ? grandSubtotal : 0;
    const finalPayable = Math.max(0, grandSubtotal - discount);
    const statusHtml = allPaid
        ? `<span style="font-weight: 800; color: #0f172a;">${isFr ? "PAYÉ" : "PAID"}</span> <span style="display: inline-block; width: 13px; height: 13px; line-height: 13px; text-align: center; border-radius: 50%; background: #16a34a; color: #ffffff; font-size: 9px; font-weight: 900; vertical-align: middle;">&#10003;</span>`
        : `<span style="font-weight: 800; color: #b91c1c;">${isFr ? "IMPAYÉ" : "UNPAID"}</span>`;
    const receiptWin = window.open("", "_blank", "width=460,height=740");

    receiptWin.document.write(`
        <html>
        <head>
            <title>${isFr ? "Reçu" : "Receipt"} - ${primary.patient_name}</title>
            <style>
                body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; padding: 18px; color: #0f172a; background: #ffffff; margin: 0; }
                .receipt-frame { border: 2px solid #0f172a; border-radius: 4px; padding: 18px 20px; max-width: 370px; margin: 0 auto; background: #ffffff; }
            </style>
        </head>
        <body>
            <div class="receipt-frame">
                <div style="text-align: center; border-bottom: 1.5px solid #cbd5e1; padding-bottom: 10px; margin-bottom: 10px;">
                    <div style="font-size: 16px; font-weight: 800; color: #0f172a; text-transform: uppercase;">${window.HOSPITAL_NAME || "Medical Centre"}</div>
                    <div style="font-size: 12.5px; font-weight: 700; color: #1e293b; margin-top: 2px;">${isFr ? "Reçu Officiel de Facturation Patient" : "Official Patient Billing Receipt"}</div>
                    <div style="font-size: 11px; color: #64748b; margin-top: 2px;">${window.HOSPITAL_ADDRESS || ""}</div>
                </div>

                <div style="display: grid; grid-template-columns: 1.15fr 1fr; gap: 10px; border-bottom: 1.5px solid #cbd5e1; padding-bottom: 10px; font-size: 12.5px; line-height: 1.55;">
                    <div>
                        <div><strong>${isFr ? "Patient :" : "Patient:"}</strong></div>
                        <div style="color: #1e293b; margin-bottom: 3px;">${primary.patient_name}</div>
                        <div><strong>${isFr ? "N° Dossier :" : "Folder ID:"}</strong> ${primary.folder_number}</div>
                        <div><strong>${isFr ? "Compte :" : "Account:"}</strong> ${primary.hmo_label}</div>
                    </div>
                    <div>
                        <div style="display: flex; justify-content: space-between;">
                            <strong>${isFr ? "Date :" : "Date:"}</strong>
                            <span>${dateStr}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; margin-top: 6px;">
                            <strong>${isFr ? "Heure :" : "Time:"}</strong>
                            <span>${timeStr}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 4px;">
                            <strong>${isFr ? "Statut :" : "Status:"}</strong>
                            <span>${statusHtml}</span>
                        </div>
                    </div>
                </div>

                ${sectionsHtml}

                <div style="padding-top: 10px;">
                    <div style="display: flex; justify-content: space-between; font-size: 13.5px; color: #1e293b; margin-bottom: 4px;">
                        <span>${isFr ? "Sous-total" : "Subtotal"}</span>
                        <span style="font-weight: 700;">${currPrefix}${grandSubtotal.toLocaleString()}</span>
                    </div>
                    ${primary.is_hmo ? `
                    <div style="display: flex; justify-content: space-between; font-size: 13px; color: #059669; margin-bottom: 4px;">
                        <span>${isFr ? "Couverture HMO" : "HMO Coverage"}</span>
                        <span style="font-weight: 700;">-${currPrefix}${discount.toLocaleString()}</span>
                    </div>` : ""}
                    <div style="display: flex; justify-content: space-between; align-items: baseline; border-top: 1.5px solid #cbd5e1; padding-top: 7px; margin-top: 4px; font-size: 16.5px; font-weight: 900; color: #0f172a;">
                        <span>${isFr ? "TOTAL À PAYER" : "TOTAL DUE"}</span>
                        <span>${currPrefix}${finalPayable.toLocaleString()}</span>
                    </div>
                </div>

                <div style="text-align: center; margin-top: 12px; font-size: 11.5px; font-style: italic; color: #64748b;">
                    ${isFr ? "Merci d'avoir choisi" : "Thank you for choosing"} ${window.HOSPITAL_NAME || "us"}!
                </div>
            </div>
            <script>window.onload = function() { window.print(); };<\/script>
        </body>
        </html>
    `);
    receiptWin.document.close();
}


// =========================================================================
// 🏥 ADD HOSPITAL SERVICES - WARD & EMERGENCY MODAL CONTROLLER
// =========================================================================
const PRESET_HOSPITAL_SERVICES = [
    "Consultation Fee",
    "Card Fee",
    "Admission / Bed",
    "Emergency Ward",
    "Ambulance",
    "Oxygen Therapy",
    "Operation / Theatre Fee",
    "Nursing Care",
    "Blood Transfusion"
];

function buildHospitalServiceRowHTML(labelText, isCustom) {
    const labelCell = isCustom
        ? `<div style="display: flex; align-items: center; gap: 8px;">
               <input type="checkbox" class="hosp-svc-check" checked style="width: 17px; height: 17px; accent-color: #1d4ed8; cursor: pointer; flex-shrink: 0;">
               <input type="text" class="hosp-svc-custom-name" placeholder="Type service name e.g. Private Ward" style="width: 100%; box-sizing: border-box; padding: 7px 9px; border: 1px solid #cbd5e1; border-radius: 7px; font-size: 12.5px; font-weight: 700; outline: none;">
           </div>`
        : `<label style="display: flex; align-items: center; gap: 9px; cursor: pointer; font-size: 13.5px; font-weight: 700; color: #0f172a; margin: 0;">
               <input type="checkbox" class="hosp-svc-check" style="width: 17px; height: 17px; accent-color: #1d4ed8; cursor: pointer; flex-shrink: 0;">
               <span class="hosp-svc-label">${labelText}</span>
           </label>`;

    return `
        <div class="hosp-service-row" style="display: grid; grid-template-columns: 1.45fr 1.1fr 96px; gap: 10px; align-items: center; padding-bottom: 8px; border-bottom: 1px solid #f1f5f9;">
            ${labelCell}
            <div>
                <div style="font-size: 10.5px; font-weight: 700; color: #475569; margin-bottom: 2px;">Price</div>
                <input type="number" class="hosp-svc-price" min="0" step="100" placeholder="Enter price e.g. 10000" oninput="if(parseFloat(this.value)>0){ this.closest('.hosp-service-row').querySelector('.hosp-svc-check').checked = true; }" style="width: 100%; box-sizing: border-box; padding: 7px 9px; border: 1px solid #cbd5e1; border-radius: 7px; font-size: 12.5px; outline: none;">
            </div>
            <div>
                <div style="font-size: 10.5px; font-weight: 700; color: #475569; margin-bottom: 2px;">Qty</div>
                <div style="display: flex; align-items: center; border: 1px solid #cbd5e1; border-radius: 7px; overflow: hidden; height: 32px;">
                    <button type="button" onclick="stepHospitalServiceQty(this, -1)" style="width: 28px; height: 100%; background: #f8fafc; border: none; font-weight: 800; color: #475569; cursor: pointer;">&minus;</button>
                    <input type="number" class="hosp-svc-qty" value="1" min="1" readonly style="width: 36px; text-align: center; border: none; font-size: 12.5px; font-weight: 800; color: #0f172a; outline: none;">
                    <button type="button" onclick="stepHospitalServiceQty(this, 1)" style="width: 28px; height: 100%; background: #1d4ed8; border: none; font-weight: 800; color: #ffffff; cursor: pointer;">+</button>
                </div>
            </div>
        </div>
    `;
}

function openHospitalServicesModal() {
    const ptId = document.getElementById("fee-form-patient-id")?.value;
    if (!ptId) {
        alert("Please select a patient bill card on the left first.");
        return;
    }
    const presetContainer = document.getElementById("preset-hospital-services-container");
    if (presetContainer && presetContainer.children.length === 0) {
        presetContainer.innerHTML = PRESET_HOSPITAL_SERVICES.map((name) => buildHospitalServiceRowHTML(name, false)).join("");
    }
    document.getElementById("hospital-services-modal").style.display = "flex";
}

function stepHospitalServiceQty(btnEl, delta) {
    const qtyInput = btnEl.parentElement.querySelector(".hosp-svc-qty");
    if (!qtyInput) return;
    const nextVal = Math.max(1, (parseInt(qtyInput.value, 10) || 1) + delta);
    qtyInput.value = nextVal;
}

function addCustomHospitalServiceRow() {
    const customContainer = document.getElementById("custom-hospital-services-container");
    if (!customContainer) return;
    customContainer.insertAdjacentHTML("beforeend", buildHospitalServiceRowHTML("", true));
}

function prepareHospitalServicesSubmission() {
    const form = document.getElementById("hospital-services-batch-form");
    form.querySelectorAll(".dynamic-hidden-svc-input").forEach((el) => el.remove());

    let selectedCount = 0;
    form.querySelectorAll(".hosp-service-row").forEach((row) => {
        const checked = row.querySelector(".hosp-svc-check")?.checked;
        if (!checked) return;

        const customInput = row.querySelector(".hosp-svc-custom-name");
        const labelSpan = row.querySelector(".hosp-svc-label");
        const svcName = customInput ? customInput.value.trim() : (labelSpan ? labelSpan.textContent.trim() : "");
        const priceVal = parseFloat(row.querySelector(".hosp-svc-price")?.value || "0");
        const qtyVal = parseInt(row.querySelector(".hosp-svc-qty")?.value || "1", 10) || 1;

        if (svcName && priceVal > 0) {
            selectedCount++;
            [
                ["hospital_service_names[]", svcName],
                ["hospital_service_prices[]", priceVal],
                ["hospital_service_qtys[]", qtyVal]
            ].forEach(([k, v]) => {
                const inp = document.createElement("input");
                inp.type = "hidden";
                inp.name = k;
                inp.value = v;
                inp.className = "dynamic-hidden-svc-input";
                form.appendChild(inp);
            });
        }
    });

    if (selectedCount === 0) {
        alert("Please tick at least one service and enter a valid price greater than 0.");
        return false;
    }
    return true;
}
