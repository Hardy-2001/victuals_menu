/* =========================================================================
   🎛️ BELMEDICARE CLINICAL DASHBOARD INTERACTION ENGINE
   ========================================================================= */

(function () {
    'use strict';

    // Wait until the browser fully parses the HTML layout components
    document.addEventListener('DOMContentLoaded', function () {
        initializeSidebarNavInteractions();
        initializeAlertCardDrillDowns();
        initializeDynamicMetricCounters();
        handleTopBarDropdowns();
    });

    /**
     * 🧭 Sidebar link tracking indicators and mobile menu smooth layout states
     */
    function initializeSidebarNavInteractions() {
        const sidebarLinks = document.querySelectorAll('.sidebar-menu-links-scroller a');

        sidebarLinks.forEach(link => {
            link.addEventListener('click', function (event) {
                this.style.opacity = '0.7';
                this.style.transform = 'scale(0.98)';
                setTimeout(() => {
                    this.style.opacity = '1';
                    this.style.transform = 'scale(1)';
                }, 150);
            });
        });
    }

    /**
     * ⚠️ Interactive Hover States and Action Hooks for Critical Lab/Inpatient Alert Bars
     */
    function initializeAlertCardDrillDowns() {
        const alertCards = document.querySelectorAll('.alert-card-item');

        alertCards.forEach(card => {
            card.addEventListener('mouseenter', function() {
                this.style.transition = 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)';
                const chevron = this.querySelector('.arrow-indicator');
                if (chevron) {
                    chevron.style.transform = 'translateX(4px)';
                    chevron.style.color = '#4f46e5';
                    chevron.style.transition = 'all 0.2s ease';
                }
            });

            card.addEventListener('mouseleave', function() {
                const chevron = this.querySelector('.arrow-indicator');
                if (chevron) {
                    chevron.style.transform = 'translateX(0)';
                    chevron.style.color = '#e2e8f0';
                }
            });
        });
    }

        /**
     * 📊 ANIMATED COUNTER TRIGGERS: Runs smooth numeric incrementation loops
     */
    function initializeDynamicMetricCounters() {
        // Disables the running counter loop to load data instantly on page load
        return;
    }


    /**
     * 🔔 MASTHEAD ADMINISTRATIVE ACCOUNT PANEL TOGGLES
     */
    function handleTopBarDropdowns() {
        const topBarButtons = document.querySelectorAll('.masthead-action-icon');
        const staffAvatarCard = document.querySelector('.staff-identity-meta-card');

        if (staffAvatarCard) {
            staffAvatarCard.addEventListener('click', function(event) {
                event.stopPropagation();
                this.classList.toggle('panel-focused-glow');
                this.style.borderColor = '#4f46e5';
                setTimeout(() => { this.style.borderColor = '#e2e8f0'; }, 600);
            });
        }

        topBarButtons.forEach(button => {
            button.addEventListener('click', function(event) {
                event.stopPropagation();
                const iconInside = this.querySelector('i');
                if (iconInside) {
                    iconInside.style.color = '#4f46e5';
                    setTimeout(() => { iconInside.style.color = '#64748b'; }, 400);
                }
            });
        });
    }

    /**
     * 🎚️ ADVANCED CONTROLS QUAD-TAB PANEL SWITCH SWITCH ENGINE
     * Mounts visibility configuration changes dynamically on the dashboard tab deck views.
     */
    function switchHospitalTab(evt, tabId) {
        var i, tabcontent, tablinks;

        // Hide all panel views inside the stage block wrapper canvas
        tabcontent = document.getElementsByClassName("hms-tab-pane-view");
        for (i = 0; i < tabcontent.length; i++) {
            tabcontent[i].style.display = "none";
        }

        // Strip focus styling rules from alternative tab headers row options
        tablinks = document.getElementsByClassName("hms-tab-btn");
        for (i = 0; i < tablinks.length; i++) {
            tablinks[i].style.color = "var(--sidebar-text-muted)";
            tablinks[i].style.borderBottomColor = "transparent";
            tablinks[i].style.backgroundColor = "transparent";
        }

        // Render target card visible and append blue visual metrics line indicators
        const activePane = document.getElementById(tabId);
        if (activePane) {
            activePane.style.display = "block";
        }

        evt.currentTarget.style.color = "var(--primary-blue)";
        evt.currentTarget.style.borderBottomColor = "var(--primary-blue)";
        evt.currentTarget.style.backgroundColor = "var(--surface-pure-white)";
    }

    // Expose layout tab switch trigger method directly to window layout scope so inline html actions can capture it natively
    window.switchHospitalTab = switchHospitalTab;

    // Expose structural module registers to window namespace safely
    window.BelmedicareEngine = {
        status: "Active Operational Interface Cluster"
    };

        /**
     * 📸 AUTOMATED INTERACTIVE AVATAR FILE FORM HANDLER
     * Catches the image from the hidden picker form, posts it over the session channel,
     * and refreshes the display circle without stalling your workspace dashboard!
     */
    function submitAvatarViaAjax() {
        const filePicker = document.getElementById('hmsAvatarHiddenFilePicker');
        const formElement = document.getElementById('hmsAvatarAjaxForm');

        if (!filePicker || !filePicker.files || filePicker.files.length === 0) return;

        const formData = new FormData(formElement);

        // Build the active URL dynamically using current workspace pathing parameters
        const currentPath = window.location.pathname;
        const tenantSlug = currentPath.split('/')[1] || 'belmedicare';
        const targetUrl = `/${tenantSlug}/portal/avatar-upload/`;

        // Dispatch background query stream to database
        fetch(targetUrl, {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                // Instantly update the image src inside the clickable frame trigger layout circle
                const avatarImages = document.querySelectorAll('.clickable-avatar-frame-trigger img');
                if (avatarImages.length > 0) {
                    avatarImages.forEach(img => { img.src = data.image_url; });
                } else {
                    // Fallback to reload the framework context cleanly to mount the image over text initials
                    window.location.reload();
                }
            } else {
                alert(`Upload Alert: ${data.message}`);
            }
        })
        .catch(err => {
            console.error('Core visual asset loader failure:', err);
            window.location.reload();
        });
    }

    // Expose functional method securely to window namespace scope
    window.submitAvatarViaAjax = submitAvatarViaAjax;

})();

