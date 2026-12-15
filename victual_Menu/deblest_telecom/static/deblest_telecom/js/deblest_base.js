(function () {
    const bodyEl = document.body;
    const WHATSAPP_PHONE = (bodyEl.getAttribute('data-whatsapp-phone') || '').replace(/[^0-9]/g, '');
    const BUSINESS_NAME = bodyEl.getAttribute('data-business-name') || 'Deblest Enterprise Nigeria Limited';

    function toggleDeblestMobileMenu() {
        const menu = document.getElementById('deblestNavMenu');
        if (menu) {
            menu.classList.toggle('mobile-open');
        }
    }

    function openDeblestWhatsApp(customTopic) {
        if (!WHATSAPP_PHONE) {
            alert('WhatsApp consultation line is not configured yet.');
            return;
        }
        const topic = customTopic || 'Telecommunications Deployment, Network Integration & Power Consultation';
        const message =
            'Hello *' + BUSINESS_NAME + '*,\n\n' +
            'I would like to book an engineering consultation / site survey regarding:\n' +
            '*' + topic + '*\n\n' +
            'Please let me know when Engr. Blessed and the technical team are available.';

        const encoded = encodeURIComponent(message);
        const appUrl = 'whatsapp://send?phone=' + WHATSAPP_PHONE + '&text=' + encoded;
        const webUrl = 'https://whatsapp.com' + WHATSAPP_PHONE + '&text=' + encoded;

        window.location.href = appUrl;
        setTimeout(function () {
            if (!document.hidden) {
                window.open(webUrl, '_blank');
            }
        }, 1500);
    }

    function submitDeblestInquiryForm() {
        const nameEl = document.getElementById('deblestInqName');
        const companyEl = document.getElementById('deblestInqCompany');
        const serviceEl = document.getElementById('deblestInqService');
        const locationEl = document.getElementById('deblestInqLocation');
        const scopeEl = document.getElementById('deblestInqScope');

        const clientName = nameEl ? nameEl.value.trim() : '';
        const company = companyEl ? companyEl.value.trim() : 'Individual / Organization';
        const service = serviceEl ? serviceEl.value : 'Telecom & Network Deployment';
        const location = locationEl ? locationEl.value.trim() : 'Lagos, Nigeria';
        const scope = scopeEl ? scopeEl.value.trim() : '';

        if (!clientName) {
            alert('Please enter your full name before sending your inquiry.');
            return;
        }

        const fullMessage =
            'Hello *' + BUSINESS_NAME + '*,\n\n' +
            '*Client Name:* ' + clientName + '\n' +
            '*Organization:* ' + company + '\n' +
            '*Service Required:* ' + service + '\n' +
            '*Site Location:* ' + location + '\n' +
            '*Project Brief:* ' + (scope || 'Requesting technical assessment and site survey.');

        const encoded = encodeURIComponent(fullMessage);
        const appUrl = 'whatsapp://send?phone=' + WHATSAPP_PHONE + '&text=' + encoded;
        const webUrl = 'https://whatsapp.com' + WHATSAPP_PHONE + '&text=' + encoded;

        window.location.href = appUrl;
        setTimeout(function () {
            if (!document.hidden) {
                window.open(webUrl, '_blank');
            }
        }, 1500);
    }

    window.toggleDeblestMobileMenu = toggleDeblestMobileMenu;
    window.openDeblestWhatsApp = openDeblestWhatsApp;
    window.submitDeblestInquiryForm = submitDeblestInquiryForm;
})();
