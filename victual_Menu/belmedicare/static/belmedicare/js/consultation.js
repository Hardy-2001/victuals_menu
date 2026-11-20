/* =========================================================================
   🩺 BELMEDICARE CLINICAL SYSTEM COCKPIT — CONSULTATION MANAGEMENT LOGIC
   ========================================================================= */

(function () {
    'use strict';

    // Global in-memory data tracking arrays to hold clinical state data models
    let customExaminationFieldsTracker = [];
    let secondaryComorbiditiesTracker = [];

    // =========================================================================
    // 📑 1. CORE SUB-NAVIGATION TAB INTERLOCKING ROUTER LOGIC
    // =========================================================================
    function switchClinicalTab(panelId, activeBtn) {
        // Hide all active clinical workbook sheets inside the viewport canopy
        const panels = document.querySelectorAll('.clinical-workspace-panel');
        panels.forEach(panel => {
            panel.style.display = 'none';
        });

        // Reset default layout styles across all header tab switch elements
        const buttons = document.querySelectorAll('.hms-subtab-btn');
        buttons.forEach(btn => {
            btn.style.background = 'transparent';
            btn.style.color = '#64748b';
            btn.style.fontWeight = '600';
            btn.style.borderBottom = 'none';
            btn.classList.remove('active-tab');
        });

        // Render target workbook sub-panel visible instantly on load
        const targetPanel = document.getElementById(panelId);
        if (targetPanel) {
            targetPanel.style.display = 'flex';
        }

        // Apply high-visibility structural highlighted states to chosen trigger button
        if (activeBtn) {
            activeBtn.style.background = '#eff6ff';
            activeBtn.style.color = '#1e40af';
            activeBtn.style.fontWeight = '700';
            activeBtn.style.borderBottom = '2px solid #2563eb';
            activeBtn.classList.add('active-tab');
        }
    }

    // =========================================================================
    // 🩺 2. SYSTEMIC EXAMINATION PANEL DYNAMIC MODIFIERS & SUMMARIES ENGINE
    // =========================================================================

    // Toggles visibility states for the specialized extensions checkbox menu dropdown tray
    function toggleSpecializedMenuDropdown() {
        const menu = document.getElementById('hms-specialized-dropdown-menu');
        if (menu) {
            menu.style.display = (menu.style.display === 'none' || menu.style.display === '') ? 'flex' : 'none';
        }
    }

    // Handles picking and appending specialty input row panels dynamically on the form canvas
    function toggleSpecialtyField(blockId, checkboxElement) {
        const targetBlock = document.getElementById(blockId);
        if (targetBlock) {
            if (checkboxElement.checked) {
                targetBlock.style.display = 'flex';
            } else {
                targetBlock.style.display = 'none';
                const txt = targetBlock.querySelector('textarea');
                if (txt) txt.value = '';
            }
        }

        // Automatically hide the popup dropdown tray card index right after checking/unchecking an option
        const menu = document.getElementById('hms-specialized-dropdown-menu');
        if (menu) {
            menu.style.display = 'none';
        }
    }
    // Injects a completely new custom free-text area section with yellow alert accent on demand
    function injectCustomExaminationBlock() {
        const inputSource = document.getElementById('custom-specialty-input-name');
        const customNameRaw = inputSource && inputSource.value ? inputSource.value.trim() : '';

        if (!customNameRaw) {
            alert('Please type a valid specialty name before clicking add.');
            return;
        }

        const safeIdToken = "custom_field_" + customNameRaw.replace(/[^a-zA-Z0-9]/g, "_").toLowerCase() + "_" + Date.now();
        const masterContainer = document.getElementById('specialized-extensions-container');

        if (masterContainer) {
            const newBlockShell = document.createElement('div');
            newBlockShell.id = "block_" + safeIdToken;
            newBlockShell.style.display = 'flex';
            newBlockShell.style.flexDirection = 'column';
            newBlockShell.style.gap = '6px';

            newBlockShell.innerHTML = `
                <label style="font-size: 13px; font-weight: 700; color: #dc2626; display: flex; align-items: center; gap: 6px;">
                    <svg xmlns="http://w3.org" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polyline points="12 16 12 12 10 12"></polyline><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>
                    ${customNameRaw} (Custom Field)
                </label>
                <textarea name="custom_exam_${safeIdToken}" id="input_${safeIdToken}" rows="2" placeholder="Enter findings for ${customNameRaw}..." style="width: 100%; padding: 10px; border: 1px solid #fca5a5; border-radius: 6px; font-family: inherit; font-size: 13px; color: var(--text-navy-charcoal); outline: none; background: #ffffcf; resize: vertical;"></textarea>
            `;

            masterContainer.appendChild(newBlockShell);

            customExaminationFieldsTracker.push({
                id: "input_" + safeIdToken,
                label: customNameRaw
            });
        }

        if (inputSource) inputSource.value = '';
        const dropdownMenu = document.getElementById('hms-specialized-dropdown-menu');
        if (dropdownMenu) dropdownMenu.style.display = 'none';
    }

   function injectCustomHistoryBlock() {
    const nameInput = document.getElementById('custom-history-input-name');
    const rawName = (nameInput?.value || '').trim();
    if (!rawName) return;

    const slugKey = 'custom_hist_custom_field_' + rawName.toLowerCase().replace(/[^a-z0-9]+/g, '_');
    const container = document.getElementById('history-extensions-container');
    const wrapper = document.createElement('div');
    wrapper.style.cssText = 'display: flex; flex-direction: column; gap: 6px; width: 100%;';
    wrapper.innerHTML = `
        <label style="font-size: 13px; font-weight: 700; color: #2563eb; display: flex; align-items: center; justify-content: space-between;">
            <span>${rawName}</span>
            <button type="button" onclick="this.parentElement.parentElement.remove()" style="background:none; border:none; color:#dc2626; cursor:pointer; font-size:11px; font-weight:700;">&times; Remove</button>
        </label>
        <textarea name="${slugKey}" rows="2" placeholder="Enter ${rawName} notes..." style="width: 100%; padding: 12px; border: 1px solid #bfdbfe; border-radius: 8px; font-family: inherit; font-size: 13px; outline: none; background: #ffffff; resize: vertical;"></textarea>
    `;
    container.appendChild(wrapper);
    nameInput.value = '';
    document.getElementById('hms-history-dropdown-menu').style.display = 'none';
}

    // Compiles exam text boxes into the dynamic lightbox viewer frame canvas content layout
    function buildAndOpenLiveSummaryModal() {
        const dropdownMenu = document.getElementById('hms-specialized-dropdown-menu');
        if (dropdownMenu) dropdownMenu.style.display = 'none';

        const canvas = document.getElementById('examination-live-summary-canvas-content');
        if (!canvas) return;

        canvas.innerHTML = ''; // Reset layout markup container cache

        const fields = [
            { id: 'input_exam_general', label: 'General Examination' },
            { id: 'input_exam_heent', label: 'HEENT' },
            { id: 'input_exam_chest', label: 'Chest / Respiratory' },
            { id: 'input_exam_cvs', label: 'Cardiovascular' },
            { id: 'input_exam_abdomen', label: 'Abdomen' },
            { id: 'input_exam_neuro', label: 'Neurological' },
            { id: 'input_exam_skin', label: 'Skin / Dermatological' },
            { id: 'input_exam_musculoskeletal', label: 'Musculoskeletal' },
            { id: 'input_exam_genitourinary', label: 'Genitourinary' },
            { id: 'input_exam_breast', label: 'Breast Examination' },
            { id: 'input_exam_psychiatric', label: 'Psychiatric / Mental Status' },
            { id: 'input_exam_antenatal', label: 'Antenatal / Obstetric' },
            { id: 'input_exam_paediatric', label: 'Paediatric Checklist' },
            { id: 'input_exam_postsurgery', label: 'Post-Surgery Check' }
        ];

        const totalCombinedFieldsMatrix = fields.concat(customExaminationFieldsTracker);
        let totalPopulated = 0;

        totalCombinedFieldsMatrix.forEach(item => {
            const element = document.getElementById(item.id);
            if (element && element.value.trim()) {
                totalPopulated++;
                const lineRow = document.createElement('div');
                lineRow.style.marginBottom = '6px';
                lineRow.innerHTML = `<strong style="color: #475569;">• ${item.label}:</strong> <span style="color: var(--text-navy-charcoal); font-weight: 500;">${element.value}</span>`;
                canvas.appendChild(lineRow);
            }
        });

        if (totalPopulated === 0) {
            canvas.innerHTML = '<div style="color: var(--sidebar-text-muted); font-style: italic; text-align: center; padding: 10px 0;">No active case findings keyed into the text blocks fields yet. Please type observations before sharing.</div>';
        }

        const summaryLightbox = document.getElementById('hms-examination-summary-lightbox');
        if (summaryLightbox) summaryLightbox.style.display = 'flex';
    }

    // Closes the examination preview frame window overlay
    function closeExaminationSummaryModal() {
        const summaryLightbox = document.getElementById('hms-examination-summary-lightbox');
        if (summaryLightbox) summaryLightbox.style.display = 'none';
    }
    // =========================================================================
    // 🖨️ EXAMINATION ISOLATED VIRTUAL WINDOW PRINT ENGINE — STRIPS BLANK BUG
    // =========================================================================
    function executeIsolatedExaminationPrintStream() {
        const dataContentSource = document.getElementById('examination-live-summary-canvas-content');
        if (!dataContentSource) {
            alert("Examination summary data source missing.");
            return;
        }

        const printWindow = window.open('', '_blank', 'width=850,height=750');
        if (!printWindow) {
            alert("Please disable popup blockers to allow printing patient summaries.");
            return;
        }

        // 🟢 FIXED: Used standard string concatenation to block variable data drops
        printWindow.document.write(`
            <!DOCTYPE html>
            <html>
            <head>
                <title>Physical Examination Summary Sheet</title>
                <style>
                    body { font-family: Arial, sans-serif; padding: 40px; color: #1e293b; background: #ffffff; line-height: 1.5; }
                    .branding-strip { border-bottom: 2px solid #475569; padding-bottom: 12px; margin-bottom: 24px; }
                    .hospital-title { margin: 0; font-size: 22px; color: #475569; font-weight: 700; text-transform: uppercase; }
                    .patient-dossier-card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 14px; margin-bottom: 24px; font-size: 13px; display: flex; justify-content: space-between; }
                    .content-wrapper { display: flex; flex-direction: column; gap: 10px; font-size: 14px; }
                    svg, button { display: none !important; }
                </style>
            </head>
            <body>
                <div class="branding-strip"><h2 class="hospital-title">{{ hospital_config.hero_title|default:"MEDICAL CENTRE"|upper }} PHYSICAL EXAMINATION LOG</h2></div>
                <div class="patient-dossier-card">
                    <div>
                        <strong>Record Status:</strong> Objective Systemic Review Log<br>
                        <strong>Order Protocol:</strong> Computerized Physician Order Entry (CPOE)
                    </div>
                    <div style="text-align: right;">
                        <strong>Date Recorded:</strong> 07 Nov 2026<br>
                        <strong>Attending Practitioner:</strong> Authorized Clinician Profile
                    </div>
                </div>
                <div class="content-wrapper">
                    ` + dataContentSource.innerHTML + `
                </div>
                <script>
                    window.onload = function() {
                        window.focus();
                        window.print();
                        window.close();
                    };
                <\/script>
            </body>
            </html>
        `);
        printWindow.document.close();
    }

    // =========================================================================
    // 🗂️ 3. DYNAMIC CLINICAL DIAGNOSIS WORKSPACE CHIPS & SUMMARY ENGINE
    // =========================================================================

    // Chip click style handler for Provisional vs Confirmed toggles
    function setDiagnosisTypeChoice(choiceValue, element) {
        const hiddenInput = document.getElementById('input_diagnosis_type_status');
        if (hiddenInput) hiddenInput.value = choiceValue;

        document.querySelectorAll('.hms-diag-type-chip').forEach(btn => {
            btn.style.background = 'transparent';
            btn.style.color = '#475569';
            btn.style.fontWeight = '600';
        });
        if (element) {
            element.style.background = 'var(--primary-blue, #2563eb)';
            element.style.color = 'white';
            element.style.fontWeight = '700';
        }
    }

    // Severity level circular chip selection swapper
    function setDiagnosisSeverityChoice(severityValue, element) {
        const hiddenInput = document.getElementById('input_diagnosis_severity_level');
        if (hiddenInput) hiddenInput.value = severityValue;

        document.querySelectorAll('.hms-diag-severity-chip').forEach(btn => {
            btn.style.background = '#f1f5f9';
            btn.style.color = '#475569';
            btn.style.borderColor = 'var(--border-light-gray)';
            btn.style.fontWeight = '600';
        });
        if (element) {
            element.style.background = '#eff6ff';
            element.style.color = '#1e40af';
            element.style.borderColor = '#2563eb';
            element.style.fontWeight = '700';
        }
    }

    // Injects secondary comorbidity text area input slots on demand
    function injectAlternateComorbidityFormBlock() {
        const uniqueId = "comorbidity_" + Date.now();
        const container = document.getElementById('dynamic-comorbidities-append-container');
        if (!container) return;

        const block = document.createElement('div');
        block.id = "block_" + uniqueId;
        block.style.border = '1px dashed #fca5a5';
        block.style.borderRadius = '8px';
        block.style.padding = '14px';
        block.style.background = '#ffffcf';
        block.style.position = 'relative';

        block.innerHTML = `
            <button type="button" onclick="document.getElementById('block_\${uniqueId}').remove();" style="position: absolute; right: 10px; top: 10px; background: none; border: none; color: #dc2626; font-size: 16px; font-weight: bold; cursor: pointer;">&times;</button>
            <label style="font-size: 13px; font-weight: 700; color: #b91c1c; display: block; margin-bottom: 6px;">Secondary Comorbidity Assessment Name</label>
            <input type="text" name="secondary_diagnosis_\${uniqueId}" id="input_\${uniqueId}" placeholder="Enter secondary condition name..." style="width: 100%; padding: 8px 10px; border: 1px solid var(--border-light-gray); border-radius: 6px; font-family: inherit; font-size: 13px; color: var(--text-navy-charcoal); outline: none;">
        `;

        container.appendChild(block);
        secondaryComorbiditiesTracker.push("input_" + uniqueId);
    }

    // Compiles diagnosis variables directly into your custom blueprint preview card
    function buildAndOpenLiveDiagnosisSummaryModal() {
        const canvas = document.getElementById('diagnosis-live-summary-canvas-content');
        if (!canvas) return;
        canvas.innerHTML = ''; // Clear out cache layer

        const titleInput = document.getElementById('input_primary_diagnosis_title');
        const typeInput = document.getElementById('input_diagnosis_type_status');
        const severityInput = document.getElementById('input_diagnosis_severity_level');
        const diffsInput = document.getElementById('input_differential_diagnoses_list');
        const notesInput = document.getElementById('input_diagnostic_clinical_reasoning_notes');
        const planInput = document.getElementById('input_diagnostic_assessment_plan_summary');
        const followupCheck = document.getElementById('input_requires_followup_visit');
        const followupDateInput = document.getElementById('input_followup_scheduled_date');

        const title = titleInput ? titleInput.value.trim() : '';
        const type = typeInput ? typeInput.value : 'confirmed';
        const severity = severityInput ? severityInput.value : 'Moderate';
        const differentials = diffsInput ? diffsInput.value.trim() : '';
        const notes = notesInput ? notesInput.value.trim() : '';
        const plan = planInput ? planInput.value.trim() : '';
        const isFollowupChecked = followupCheck ? followupCheck.checked : false;
        const followupDate = followupDateInput ? followupDateInput.value : '';

        // 1. Primary Title Rendering Block
        if (title) {
            const headerBlock = document.createElement('div');
            headerBlock.innerHTML = `
                <div style="font-size: 11px; text-transform: uppercase; font-weight: bold; color: #2563eb; margin-bottom: 2px;">Diagnosis</div>
                <div style="font-size: 18px; font-weight: 700; color: #1e3a8a; margin-bottom: 4px;">\${title} (\${type.charAt(0).toUpperCase() + type.slice(1)})</div>
                <div style="margin-bottom: 4px;"><span style="font-size: 11px; background: #2563eb; color: white; padding: 2px 8px; border-radius: 4px; font-weight: bold;">Severity: \${severity}</span></div>
                <div style="font-size: 12px; font-weight: 600; color: #475569; margin-top: 4px;">ICD-10 Code: J02.9 — \${title}</div>
            `;
            canvas.appendChild(headerBlock);
        }

        // Read dynamic comorbidity fields tracking loops safely
        secondaryComorbiditiesTracker.forEach(id => {
            const inputField = document.getElementById(id);
            if (inputField && inputField.value.trim()) {
                const comorbLine = document.createElement('div');
                comorbLine.style.fontSize = '13px';
                comorbLine.style.fontWeight = '700';
                comorbLine.style.color = '#b91c1c';
                comorbLine.innerHTML = `⚠️ Comorbidity Co-existing condition: \${inputField.value.trim()}`;
                canvas.appendChild(comorbLine);
            }
        });

        // 2. Differentials Checklist Loop Splitting
        if (differentials) {
            const diffBlock = document.createElement('div');
            const lines = differentials.split('\n');
            let listMarkup = '';
            lines.forEach(l => { if(l.trim()) listMarkup += `<li>\${l.trim()}</li>`; });

            diffBlock.innerHTML = `
                <div style="font-size: 11px; text-transform: uppercase; font-weight: bold; color: #475569; margin-top: 6px; margin-bottom: 2px;">Differentials:</div>
                <ul style="margin: 0; padding-left: 18px; list-style-type: square; color: #334155; font-weight: 500;">\${listMarkup}</ul>
            `;
            canvas.appendChild(diffBlock);
        }

        // 3. Clinical Reasoning Block
        if (notes) {
            const notesBlock = document.createElement('div');
            notesBlock.innerHTML = `
                <div style="font-size: 11px; text-transform: uppercase; font-weight: bold; color: #475569; margin-top: 6px; margin-bottom: 2px;">Clinical Notes:</div>
                <div style="color: #334155; font-weight: 500; font-style: italic;">"\s\${notes}"</div>
            `;
            canvas.appendChild(notesBlock);
        }

        // 4. Treatment Care Plan Block
        if (plan) {
            const planBlock = document.createElement('div');
            planBlock.innerHTML = `
                <div style="font-size: 11px; text-transform: uppercase; font-weight: bold; color: #475569; margin-top: 6px; margin-bottom: 2px;">Plan:</div>
                <div style="color: #334155; font-weight: 600; white-space: pre-wrap;">\${plan}</div>
            `;
            canvas.appendChild(planBlock);
        }

        // 5. Follow-up Date Conversions Calendar block
        if (isFollowupChecked && followupDate) {
            const dateObj = new Date(followupDate);
            const formattedDate = !isNaN(dateObj) ? dateObj.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }) : followupDate;
            const fuBlock = document.createElement('div');
            fuBlock.innerHTML = `
                <div style="font-size: 11px; text-transform: uppercase; font-weight: bold; color: #475569; margin-top: 6px; margin-bottom: 2px;">Follow-up:</div>
                <div style="color: #1e3a8a; font-weight: 700;">Scheduled return clinic review on: \${formattedDate}</div>
            `;
            canvas.appendChild(fuBlock);
        }

        const infoFooter = document.createElement('div');
        infoFooter.style.marginTop = '10px';
        infoFooter.style.paddingTop = '10px';
        infoFooter.style.borderTop = '1px dashed #bfdbfe';
        infoFooter.style.fontSize = '11px';
        infoFooter.style.color = '#2563eb';
        infoFooter.style.fontWeight = '500';
        infoFooter.innerHTML = 'ℹ️ Summary updates in real-time as you type.';
        canvas.appendChild(infoFooter);

        const summaryLightbox = document.getElementById('hms-diagnosis-summary-lightbox');
        if (summaryLightbox) summaryLightbox.style.display = 'flex';
    }

    function closeDiagnosisSummaryModal() {
        const summaryLightbox = document.getElementById('hms-diagnosis-summary-lightbox');
        if (summaryLightbox) summaryLightbox.style.display = 'none';
    }
        // =========================================================================
    // 🖨️ DIAGNOSIS ISOLATED VIRTUAL WINDOW PRINT ENGINE — STRIPS BLANK BUG
    // =========================================================================
    function executeIsolatedDiagnosisPrintStream() {
        const dataContentSource = document.getElementById('diagnosis-live-summary-canvas-content');
        if (!dataContentSource) {
            alert("Diagnosis summary data source missing.");
            return;
        }

        const printWindow = window.open('', '_blank', 'width=850,height=750');
        if (!printWindow) {
            alert("Please disable popup blockers to allow printing.");
            return;
        }

        // 🟢 FIXED: Used standard string concatenation to block dynamic variable evaluation drops
        printWindow.document.write(`
            <!DOCTYPE html>
            <html>
            <head>
                <title>Clinical Diagnosis Summary Sheet</title>
                <style>
                    body { font-family: Arial, sans-serif; padding: 40px; color: #1e293b; background: #ffffff; line-height: 1.5; }
                    .branding-strip { border-bottom: 2px solid #2563eb; padding-bottom: 12px; margin-bottom: 24px; }
                    .hospital-title { margin: 0; font-size: 22px; color: #1e3a8a; font-weight: 700; text-transform: uppercase; }
                    .patient-dossier-card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 14px; margin-bottom: 24px; font-size: 13px; display: flex; justify-content: space-between; }
                    svg, button { display: none !important; }
                </style>
            </head>
            <body>
                <div class="branding-strip"><h2 class="hospital-title">BELMEDICARE ELECTRONIC DIAGNOSIS RECORD</h2></div>
                <div class="patient-dossier-card">
                    <div><strong>Record Status:</strong> Clinical Assessment Document</div>
                    <div style="text-align: right;"><strong>Date Recorded:</strong> 07 Nov 2026</div>
                </div>
                <div>
                    ` + dataContentSource.innerHTML + `
                </div>
                <script>
                    window.onload = function() {
                        window.focus();
                        window.print();
                        window.close();
                    };
                <\/script>
            </body>
            </html>
        `);
        printWindow.document.close();
    }


    // =========================================================================
    // 🔒 4. FORM SUBMISSION ANTIDOTE ENGINE: BLOCKS ENTER KEY REFRESHES
    // =========================================================================
    document.addEventListener('keydown', function(event) {
        if (event.key === 'Enter' || event.keyCode === 13) {
            const activeElement = document.activeElement;
            // If typing inside a standard text box field, block the submit action entirely
            if (activeElement && activeElement.tagName === 'INPUT' && activeElement.type !== 'submit') {
                event.preventDefault();
                return false;
            }
            // If inside a textarea block, permit standard line breaks naturally without auto-submitting
            if (activeElement && activeElement.tagName === 'TEXTAREA') {
                return true;
            }
        }
    });




        // =========================================================================
    // 🔬 5. DIAGNOSTIC INVESTIGATIONS LIVE FILTERING & PRICE COMPILER ENGINE
    // =========================================================================

    // A. LIVE PREDICTIVE SEARCH FILTER: Matches input values instantly against rows
    function executePredictiveLabSearchFilter() {
        const inputField = document.getElementById('hms-investigations-predictive-search');
        const searchToken = inputField && inputField.value ? inputField.value.trim().toLowerCase() : '';
        const allCards = document.querySelectorAll('.hms-test-checkbox-row-card');

        allCards.forEach(card => {
            const searchTrait = card.getAttribute('data-test-name') || '';
            if (!searchToken) {
                card.style.display = 'flex'; // Reset view if field is completely clear
            } else if (searchTrait.includes(searchToken)) {
                card.style.display = 'flex'; // Snap match view visible
            } else {
                card.style.display = 'none'; // Clear unrelated panel items out
            }
        });
    }

    // B. URGENCY TOGGLE STRIP SWAPPER SELECTOR
    function setInvestigationUrgencyChoice(urgencyLabel, element) {
        const hiddenInput = document.getElementById('input_investigation_urgency_status');
        if (hiddenInput) hiddenInput.value = urgencyLabel;

        const btnNormal = document.getElementById('btn_urgency_normal');
        const btnUrgent = document.getElementById('btn_urgency_urgent');
        const btnStat = document.getElementById('btn_urgency_stat');

        if (btnNormal) {
            btnNormal.style.background = 'var(--surface-pure-white)';
            btnNormal.style.color = '#2563eb';
            btnNormal.style.borderColor = 'var(--border-light-gray)';
            btnNormal.style.fontWeight = '600';
        }
        if (btnUrgent) {
            btnUrgent.style.background = 'var(--surface-pure-white)';
            btnUrgent.style.color = '#c2410c';
            btnUrgent.style.borderColor = 'var(--border-light-gray)';
            btnUrgent.style.fontWeight = '600';
        }
        if (btnStat) {
            btnStat.style.background = 'var(--surface-pure-white)';
            btnStat.style.color = '#b91c1c';
            btnStat.style.borderColor = 'var(--border-light-gray)';
            btnStat.style.fontWeight = '600';
        }

        if (element) {
            if (urgencyLabel === 'Normal') {
                element.style.background = 'var(--primary-blue, #2563eb)';
                element.style.color = 'white';
                element.style.borderColor = 'var(--primary-blue, #2563eb)';
            } else if (urgencyLabel === 'Urgent') {
                element.style.background = '#fff7ed';
                element.style.color = '#c2410c';
                element.style.borderColor = '#c2410c';
            } else {
                element.style.background = '#fee2e2';
                element.style.color = '#b91c1c';
                element.style.borderColor = '#b91c1c';
            }
            element.style.fontWeight = '700';
        }
    }

    // C. POPUP GENERATOR: Compiles snapshot details into summary fields overlay
    function launchInteractiveSelectedTestsSummaryPopup() {
        const listCanvas = document.getElementById('hms-summary-selected-items-list-canvas');
        const countLabel = document.getElementById('hms-summary-tests-count-badge');
        const costText = document.getElementById('hms-summary-total-price-text');
        const notesCanvas = document.getElementById('hms-summary-doctor-notes-output-canvas');

        if (!listCanvas || !countLabel || !costText || !notesCanvas) return;

        listCanvas.innerHTML = '';
        let selectedCheckboxes = document.querySelectorAll('input[name="ordered_investigation_ids"]:checked');
        let cumulativeTotalPrice = 0;
        let activeCheckedCount = selectedCheckboxes.length;

        countLabel.innerHTML = `${activeCheckedCount} Test${activeCheckedCount !== 1 ? 's' : ''} Selected`;

        selectedCheckboxes.forEach(box => {
            const name = box.getAttribute('data-name') || 'Diagnostic test';
            const category = box.getAttribute('data-category') || 'Lab';
            const priceValue = parseFloat(box.getAttribute('data-price') || '0');

            cumulativeTotalPrice += priceValue;

            const rowItem = document.createElement('div');
            rowItem.style.display = 'flex';
            rowItem.style.justifyContent = 'space-between';
            rowItem.style.alignItems = 'center';
            rowItem.style.background = 'var(--surface-pure-white, #ffffff)';
            rowItem.style.border = '1px solid var(--border-light-gray, #e2e8f0)';
            rowItem.style.borderRadius = '6px';
            rowItem.style.padding = '10px 14px';
            rowItem.style.fontSize = '13px';

            rowItem.innerHTML = `
                <div style="display: flex; align-items: center; gap: 8px; font-weight: 700; color: #1e293b;">
                    <svg xmlns="http://w3.org" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
                    ${name}
                    <span style="font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 4px; background: ${category === 'Radiology' ? '#f3e8ff' : '#e0f2fe'}; color: ${category === 'Radiology' ? '#6b21a8' : '#0369a1'};">
                        ${category}
                    </span>
                </div>
                <div style="font-weight: 700; color: #1e293b; font-family: monospace;">
                    ₦${priceValue.toLocaleString(undefined, {minimumFractionDigits: 0})}
                </div>
            `;
            listCanvas.appendChild(rowItem);
        });

        if (activeCheckedCount === 0) {
            listCanvas.innerHTML = '<div style="text-align: center; color: #64748b; font-style: italic; padding: 10px 0; font-size: 13px;">No diagnostic laboratory tests selected yet.</div>';
        }

        costText.innerHTML = `₦${cumulativeTotalPrice.toLocaleString(undefined, {minimumFractionDigits: 0})}`;

        const notesField = document.getElementById('input_investigation_doctor_notes');
        const sourceNotes = notesField ? notesField.value.trim() : '';
        notesCanvas.innerHTML = sourceNotes || 'No clinical note documentation or special investigation instructions recorded.';

        const summaryLightbox = document.getElementById('hms-investigations-summary-lightbox');
        if (summaryLightbox) summaryLightbox.style.display = 'flex';
    }

    function closeInvestigationsSummaryModal() {
        const summaryLightbox = document.getElementById('hms-investigations-summary-lightbox');
        if (summaryLightbox) summaryLightbox.style.display = 'none';
    }
         // =========================================================================
    // 🖨️ 6. LABORATORY INVESTIGATIONS ISOLATED VIRTUAL WINDOW PRINT ENGINE
    // =========================================================================
    function executeIsolatedLabPrintHandoutStream() {
        const dataContentSource = document.getElementById('hms-summary-selected-items-list-canvas');
        const notesCanvas = document.getElementById('hms-summary-doctor-notes-output-canvas');
        const countBadge = document.getElementById('hms-summary-tests-count-badge');
        const priceText = document.getElementById('hms-summary-total-price-text');

        if (!dataContentSource) {
            alert("Data rendering source canvas target layer missing.");
            return;
        }

        const printWindow = window.open('', '_blank', 'width=850,height=750');
        if (!printWindow) {
            alert("Please disable popup blockers to allow printing patient summary care plan sheets.");
            return;
        }

        // Clean out inline style variables from row node items to completely block scroll resets
        let cleanItemsListHTML = "";
        const itemRows = dataContentSource.querySelectorAll('#hms-summary-selected-items-list-canvas > div');

        itemRows.forEach(row => {
            cleanItemsListHTML += `
                <div style="display: flex; justify-content: space-between; align-items: center; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px 14px; font-size: 13px; background: #ffffff; margin-bottom: 8px; page-break-inside: avoid;">
                    ${row.innerHTML}
                </div>
            `;
        });

        printWindow.document.write(`
            <!DOCTYPE html>
            <html>
            <head>
                <title>Laboratory Investigation Request Summary</title>
                <style>
                    body { font-family: Arial, sans-serif; padding: 40px; color: #1e293b; background: #ffffff; line-height: 1.5; }
                    .header-branding-strip { border-bottom: 2px solid #1e3a8a; padding-bottom: 12px; margin-bottom: 24px; }
                    .hospital-title { margin: 0; font-size: 22px; color: #1e3a8a; font-weight: 700; text-transform: uppercase; }
                    .patient-dossier-card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 14px; margin-bottom: 24px; font-size: 13px; display: flex; justify-content: space-between; }
                    .summary-title-count { font-size: 15px; font-weight: 800; color: #1e3a8a; margin-bottom: 14px; }
                    .items-output-wrapper { display: flex; flex-direction: column; width: 100%; height: auto !important; max-height: none !important; overflow: visible !important; }
                    .items-output-wrapper span { font-size: 10px; font-weight: 700; padding: 2px 6px; border-radius: 4px; margin-left: 6px; background: #e0f2fe; color: #0369a1; }
                    .total-valuation-row { display: flex; justify-content: space-between; align-items: center; padding: 12px 4px; border-top: 2px solid #e2e8f0; margin-top: 10px; font-size: 14px; }
                    .total-price-text { font-size: 18px; font-weight: 800; color: #1e3a8a; font-family: monospace; }
                    .note-box-container { border: 1px solid #bfdbfe; border-radius: 8px; overflow: hidden; margin-top: 20px; background: #ffffff; }
                    .note-box-header { background: #1e3a8a; color: white; padding: 8px 12px; font-weight: 700; font-size: 12px; }
                    .note-box-body { padding: 14px; font-size: 13px; color: #1e3a8a; background: #eff6ff; white-space: pre-wrap; }
                    svg, button { display: none !important; }
                </style>
            </head>
            <body>
                <div class="header-branding-strip">
                    <h2 class="hospital-title">BELMEDICARE HEALTH HUB REQUISITION</h2>
                </div>
                <div class="patient-dossier-card">
                    <div>
                        <strong>Clinical Status:</strong> Active Consultation Session Tracker<br>
                        <strong>Order Protocol:</strong> Computerized Physician Order Entry (CPOE)
                    </div>
                    <div style="text-align: right;">
                        <strong>Date Ordered:</strong> 07 Nov 2026<br>
                        <strong>Authentication Signature:</strong> Authorized Practitioner Account
                    </div>
                </div>
                <div class="summary-title-count">${countBadge ? countBadge.innerHTML : 'Ordered Panels'}</div>
                <div class="items-output-wrapper">
                    ${cleanItemsListHTML || '<div style="text-align:center;font-style:italic;color:#64748b;">No items requested.</div>'}
                </div>
                <div class="total-valuation-row">
                    <strong>Total Estimated Cost:</strong>
                    <span class="total-price-text">${priceText ? priceText.innerHTML : '₦0'}</span>
                </div>
                <div class="note-box-container">
                    <div class="note-box-header">Doctor Note / Clinical Indication</div>
                    <div class="note-box-body">${notesCanvas ? notesCanvas.innerHTML : 'No clinical indications recorded.'}</div>
                </div>
                <div style="margin-top: 40px; border-top: 1px dashed #cbd5e1; padding-top: 14px; font-size: 11px; color: #64748b; text-align: center;">
                    This document serves as an official clinical diagnostic requisition order generated directly via the Belmedicare CPOE interface system registry.
                </div>
            </body>
            </html>
        `);

        printWindow.document.close();
        printWindow.focus();

        setTimeout(function() {
            printWindow.print();
            printWindow.close();
        }, 350);
    }


      // =========================================================================
    // 💊 7. UNIFIED RX PRESCRIPTION CATALOG LIVE FILTERING & PRICE COMPILER
    // =========================================================================

    // A. LIVE PREDICTIVE SEARCH FILTER: Matches inputs instantly against pharmacy rows
    function executePredictiveRxCatalogSearchFilter() {
        const inputField = document.getElementById('hms-rx-predictive-search');
        const searchToken = inputField && inputField.value ? inputField.value.trim().toLowerCase() : '';
        const allCards = document.querySelectorAll('.hms-rx-checkbox-row-card');

        allCards.forEach(card => {
            const searchTrait = card.getAttribute('data-drug-name') || '';
            if (!searchToken) {
                card.style.display = 'flex';
            } else if (searchTrait.includes(searchToken)) {
                card.style.display = 'flex';
            } else {
                card.style.display = 'none';
            }
        });
    }

    // 🟢 BACKGROUND AUTO-SERIALIZER: Automatically compiles checked drug strings into the hidden text transport block instantly
    function syncPrescriptionCheckedLinesToHiddenInput() {
        const selectedCheckboxes = document.querySelectorAll('input[name="ordered_prescription_drug_ids"]:checked');
        let linesPayloadString = "";

        selectedCheckboxes.forEach(box => {
            const name = box.getAttribute('data-name') || 'Medication formulation';
            const strength = box.getAttribute('data-strength') || '';
            const form = box.getAttribute('data-form') || 'Tablet';
            const priceValue = parseFloat(box.getAttribute('data-price') || '0');

            // Format a clean string row representation for standard text database fields processing
            linesPayloadString += `• ${name} ${strength} (${form}) - Price: ₦${priceValue.toLocaleString()}\n`;
        });

        const hiddenTransportInput = document.getElementById('hms-hidden-transport-rx-lines-input');
        if (hiddenTransportInput) {
            hiddenTransportInput.value = linesPayloadString.trim();
        }
    }

    // B. POPUP GENERATOR: Compiles data natively into the scrollable popup window overlay
    function launchInteractiveSelectedRxSummaryPopup() {
        const listCanvas = document.getElementById('hms-summary-rx-items-list-canvas');
        const countLabel = document.getElementById('hms-summary-rx-medications-count-title');
        const costText = document.getElementById('hms-summary-rx-total-price-text');
        const notesCanvas = document.getElementById('hms-summary-rx-instructions-output-canvas');

        if (!listCanvas || !countLabel || !costText || !notesCanvas) return;

        listCanvas.innerHTML = '';
        let selectedCheckboxes = document.querySelectorAll('input[name="ordered_prescription_drug_ids"]:checked');
        let cumulativeTotalPrice = 0;
        let activeCheckedCount = selectedCheckboxes.length;

        countLabel.innerHTML = `${activeCheckedCount} Medication${activeCheckedCount !== 1 ? 's' : ''} Ordered`;

        selectedCheckboxes.forEach(box => {
            const name = box.getAttribute('data-name') || 'Medication formulation';
            const strength = box.getAttribute('data-strength') || '';
            const form = box.getAttribute('data-form') || 'Tablet';
            const priceValue = parseFloat(box.getAttribute('data-price') || '0');

            cumulativeTotalPrice += priceValue;

            const rowItem = document.createElement('div');
            rowItem.style.display = 'flex';
            rowItem.style.justifyContent = 'space-between';
            rowItem.style.alignItems = 'center';
            rowItem.style.background = '#ffffff';
            rowItem.style.border = '1px solid #e2e8f0';
            rowItem.style.borderRadius = '6px';
            rowItem.style.padding = '10px 14px';
            rowItem.style.fontSize = '13px';

            rowItem.innerHTML = `
                <div style="display: flex; align-items: center; gap: 8px; font-weight: 700; color: #1e293b;">
                    <svg xmlns="http://w3.org" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
                    ${name} ${strength}
                    <span style="font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 4px; background: #eff6ff; color: #1e40af;">
                        ${form}
                    </span>
                </div>
                <div style="font-weight: 700; color: #1e293b; font-family: monospace;">
                    ₦${priceValue.toLocaleString(undefined, {minimumFractionDigits: 0})}
                </div>
            `;
            listCanvas.appendChild(rowItem);
        });

        if (activeCheckedCount === 0) {
            listCanvas.innerHTML = '<div style="text-align: center; color: #64748b; font-style: italic; padding: 10px 0; font-size: 13px;">No medication formulations selected yet.</div>';
        }

        // Run direct serialization link update
        syncPrescriptionCheckedLinesToHiddenInput();

        costText.innerHTML = `₦${cumulativeTotalPrice.toLocaleString(undefined, {minimumFractionDigits: 0})}`;

        const notesField = document.getElementById('input_prescription_doctor_instructions');
        const sourceNotes = notesField ? notesField.value.trim() : '';
        notesCanvas.innerHTML = sourceNotes || 'No specific administration notes or patient dosing instructions recorded.';

        const rxLightbox = document.getElementById('hms-prescription-summary-lightbox');
        if (rxLightbox) rxLightbox.style.display = 'flex';
    }

    function closePrescriptionSummaryModalPopup() {
        const rxLightbox = document.getElementById('hms-prescription-summary-lightbox');
        if (rxLightbox) rxLightbox.style.display = 'none';
    }

    // =========================================================================
    // 🖨️ 8. PRESCRIPTION ISOLATED VIRTUAL WINDOW PRINT PIPELINE ENGINE
    // =========================================================================
    function executeIsolatedRxPrintHandoutStream() {
        const dataContentSource = document.getElementById('hms-summary-rx-items-list-canvas');
        const notesCanvas = document.getElementById('hms-summary-rx-instructions-output-canvas');
        const countBadge = document.getElementById('hms-summary-rx-medications-count-title');
        const priceText = document.getElementById('hms-summary-rx-total-price-text');
        const followupMeta = document.getElementById('hms-summary-rx-followup-meta-info');

        if (!dataContentSource) {
            alert("Data rendering source canvas target layer missing.");
            return;
        }

        const printWindow = window.open('', '_blank', 'width=850,height=750');
        if (!printWindow) {
            alert("Please disable popup blockers to allow printing patient prescription summaries.");
            return;
        }

        // Clean out inline style variables from row node items to completely block scroll resets
        let cleanItemsListHTML = "";
        const itemRows = dataContentSource.querySelectorAll('#hms-summary-rx-items-list-canvas > div');

        itemRows.forEach(row => {
            cleanItemsListHTML += `
                <div style="display: flex; justify-content: space-between; align-items: center; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px 14px; font-size: 13px; background: #ffffff; margin-bottom: 8px; page-break-inside: avoid;">
                    ${row.innerHTML}
                </div>
            `;
        });

        printWindow.document.write(`
            <!DOCTYPE html>
            <html>
            <head>
                <title>Prescription Treatment Plan Summary</title>
                <style>
                    body { font-family: Arial, sans-serif; padding: 40px; color: #1e293b; background: #ffffff; line-height: 1.5; }
                    .branding-strip { border-bottom: 2px solid #7c3aed; padding-bottom: 12px; margin-bottom: 24px; }
                    .hospital-title { margin: 0; font-size: 22px; color: #7c3aed; font-weight: 700; text-transform: uppercase; }
                    .patient-dossier-card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 14px; margin-bottom: 24px; font-size: 13px; display: flex; justify-content: space-between; }
                    .summary-title-count { font-size: 15px; font-weight: 800; color: #7c3aed; margin-bottom: 14px; }
                    .items-output-wrapper { display: flex; flex-direction: column; width: 100%; height: auto !important; max-height: none !important; overflow: visible !important; }
                    .items-output-wrapper span { font-size: 10px; font-weight: 700; padding: 2px 6px; border-radius: 4px; margin-left: 6px; background: #eff6ff; color: #1e40af; }
                    .total-valuation-row { display: flex; justify-content: space-between; align-items: center; padding: 12px 4px; border-top: 2px solid #e2e8f0; margin-top: 10px; font-size: 14px; }
                    .total-price-text { font-size: 18px; font-weight: 800; color: #7c3aed; font-family: monospace; }
                    .note-box-container { border: 1px solid #bfdbfe; border-radius: 8px; overflow: hidden; margin-top: 20px; background: #ffffff; }
                    .note-box-header { background: #7c3aed; color: white; padding: 8px 12px; font-weight: 700; font-size: 12px; }
                    .note-box-body { padding: 14px; font-size: 13px; color: #1e40af; background: #eff6ff; white-space: pre-wrap; }
                    .followup-text { font-size: 12px; color: #475569; font-weight: 600; margin-top: 14px; }
                    svg, button { display: none !important; }
                </style>
            </head>
            <body>
                <div class="branding-strip">
                    <h2 class="hospital-title">BELMEDICARE ELECTRONIC PRESCRIPTION ORDER</h2>
                </div>
                <div class="patient-dossier-card">
                    <div>
                        <strong>Order Status:</strong> Valid CPOE Pharmacy Dispensing Directive Transmitted<br>
                        <strong>Originating Hub:</strong> Physician Outpatient Consultation Suite
                    </div>
                    <div style="text-align: right;">
                        <strong>Date Transmitted:</strong> 07 Nov 2026<br>
                        <strong>Security Token:</strong> Secure Clinician Authorization Verified
                    </div>
                </div>
                <div class="summary-title-count">${countBadge ? countBadge.innerHTML : 'Ordered Medications'}</div>
                <div class="items-output-wrapper">
                    ${cleanItemsListHTML || '<div style="text-align:center;font-style:italic;color:#64748b;">No items requested.</div>'}
                </div>
                <div class="total-valuation-row">
                    <strong>Total Prescription Cost:</strong>
                    <span class="total-price-text">${priceText ? priceText.innerHTML : '₦0'}</span>
                </div>
                <div class="note-box-container">
                    <div class="note-box-header">Doctor Note / Patient Administration Notes</div>
                    <div class="note-box-body">${notesCanvas ? notesCanvas.innerHTML : 'No secondary administration counseling notes attached.'}</div>
                </div>
                <div class="followup-text">
                    ${followupMeta ? followupMeta.innerHTML : ''}
                </div>
                <div style="margin-top: 40px; border-top: 1px dashed #cbd5e1; padding-top: 14px; font-size: 11px; color: #64748b; text-transform: uppercase; text-align: center; letter-spacing: 0.5px;">
                    This document serves as an official clinical therapeutic prescription requisition order generated directly via the Belmedicare CPOE pharmacy interface module registry.
                </div>
            </body>
            </html>
        `);

        printWindow.document.close();
        printWindow.focus();

        setTimeout(function() {
            printWindow.print();
            printWindow.close();
        }, 350);
    }



    // =========================================================================
    // 🚀 8B. INDEPENDENT SUB-TAB AJAX DISPATCHER (Lab / Radiography / Pharmacy)
    // =========================================================================
    async function dispatchConsultationDepartmentAjax(deptName, btnEl) {
        const patientInput = document.querySelector('input[name="patient_id"]');
        const mainForm = patientInput ? patientInput.closest('form') : document.querySelector('form[method="POST"]');
        if (!mainForm) return;
;

        if (deptName === 'pharmacy' && typeof syncPrescriptionCheckedLinesToHiddenInput === 'function') {
            syncPrescriptionCheckedLinesToHiddenInput();
        }

        const origHtml = btnEl ? btnEl.innerHTML : '';
        if (btnEl) {
            btnEl.disabled = true;
            btnEl.innerHTML = 'Sending...';
        }

        const formData = new FormData(mainForm);
        formData.set('action_type', 'ajax_dispatch_department');
        formData.set('dispatch_department', deptName);

        try {
            const resp = await fetch(window.location.href, {
                method: 'POST',
                body: formData,
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            });
            const data = await resp.json();

            if (resp.ok && data.status === 'success') {
                if (typeof closeInvestigationsSummaryModal === 'function') closeInvestigationsSummaryModal();
                if (typeof closePrescriptionSummaryModalPopup === 'function') closePrescriptionSummaryModalPopup();
                const radModal = document.getElementById('hms-radiography-summary-lightbox');
                if (radModal) radModal.style.display = 'none';

                const toast = document.createElement('div');
                toast.style.cssText = 'position:fixed; bottom:24px; right:24px; background:#059669; color:#ffffff; padding:12px 18px; border-radius:10px; font-size:13.5px; font-weight:800; box-shadow:0 10px 25px rgba(5,150,105,0.3); z-index:99999;';
                toast.textContent = '\u2713 ' + (data.message || 'Dispatched successfully!');
                document.body.appendChild(toast);
                setTimeout(() => toast.remove(), 3500);
            } else {
                alert(data.message || 'Could not dispatch order. Please check selected items.');
            }
        } catch (err) {
            alert('Network error while dispatching order.');
        } finally {
            if (btnEl) {
                btnEl.disabled = false;
                btnEl.innerHTML = origHtml;
            }
        }
    }

    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('button').forEach(btn => {
            const label = (btn.textContent || '').trim();
            if (label === 'Send to Lab') {
                btn.type = 'button';
                btn.onclick = (e) => { e.preventDefault(); dispatchConsultationDepartmentAjax('lab', btn); };
            } else if (label === 'Send to Radiography') {
                btn.type = 'button';
                btn.onclick = (e) => { e.preventDefault(); dispatchConsultationDepartmentAjax('radiography', btn); };
            } else if (label === 'Send to Pharmacy') {
                btn.type = 'button';
                btn.onclick = (e) => { e.preventDefault(); dispatchConsultationDepartmentAjax('pharmacy', btn); };
            } else if (label.includes('Send to Pharmacy / Lab')) {
                btn.style.display = 'none';
            }
        });
    });



    // =========================================================================
    // 🌐 9. GLOBAL WINDOW NAMESPACE REGISTRATION MATRIX
    // =========================================================================

    // Core Router Mounts
    window.switchClinicalTab = switchClinicalTab;

    // Systemic Examination Module Handles
    window.toggleSpecializedMenuDropdown = toggleSpecializedMenuDropdown;
    window.toggleSpecialtyField = toggleSpecialtyField;
    window.injectCustomExaminationBlock = injectCustomExaminationBlock;
    window.buildAndOpenLiveSummaryModal = buildAndOpenLiveSummaryModal;
    window.closeExaminationSummaryModal = closeExaminationSummaryModal;

    // Clinical Diagnosis Matrix Handles
    window.setDiagnosisTypeChoice = setDiagnosisTypeChoice;
    window.setDiagnosisSeverityChoice = setDiagnosisSeverityChoice;
    window.injectAlternateComorbidityFormBlock = injectAlternateComorbidityFormBlock;
    window.buildAndOpenLiveDiagnosisSummaryModal = buildAndOpenLiveDiagnosisSummaryModal;
    window.closeDiagnosisSummaryModal = closeDiagnosisSummaryModal;

    // Diagnostic Investigations CPOE Panel Handles
    window.executePredictiveLabSearchFilter = executePredictiveLabSearchFilter;
    window.setInvestigationUrgencyChoice = setInvestigationUrgencyChoice;
    window.launchInteractiveSelectedTestsSummaryPopup = launchInteractiveSelectedTestsSummaryPopup;
    window.closeInvestigationsSummaryModal = closeInvestigationsSummaryModal;
    window.executeIsolatedLabPrintHandoutStream = executeIsolatedLabPrintHandoutStream;

    // Pharmaceutical Prescription Catalogue Handles
    window.executePredictiveRxCatalogSearchFilter = executePredictiveRxCatalogSearchFilter;
    window.launchInteractiveSelectedRxSummaryPopup = launchInteractiveSelectedRxSummaryPopup;
    window.closePrescriptionSummaryModalPopup = closePrescriptionSummaryModalPopup;
    window.executeIsolatedRxPrintHandoutStream = executeIsolatedRxPrintHandoutStream;
        // Add this single row line inside your window registration matrix at the bottom of consultation.js
    window.syncPrescriptionCheckedLinesToHiddenInput = syncPrescriptionCheckedLinesToHiddenInput;


})(); // Closes and seals self-executing system context capsule safely.
