(function () {
    const bodyEl = document.body;
    const RENDER_ENDPOINT = bodyEl.getAttribute('data-render-url') || '/render-png/';
    let selectedHexColor = '#0f172a';
    let typingTimer = null;

    function normalizeUrl(raw) {
        let val = (raw || '').trim();
        if (!val) return 'https://corex.ng';
        if (!val.startsWith('http://') && !val.startsWith('https://')) {
            val = 'https://' + val;
        }
        return val;
    }

    function updateQrPreview() {
        const inputEl = document.getElementById('subdomainUrlInput');
        const imgEl = document.getElementById('qrPreviewImage');
        const labelEl = document.getElementById('qrTargetLabel');
        const downloadBtn = document.getElementById('downloadQrPngBtn');

        if (!inputEl || !imgEl) return;

        const cleanUrl = normalizeUrl(inputEl.value);
        const query = '?url=' + encodeURIComponent(cleanUrl) + '&color=' + encodeURIComponent(selectedHexColor);

        imgEl.src = RENDER_ENDPOINT + query;
        if (labelEl) labelEl.textContent = cleanUrl;
        if (downloadBtn) downloadBtn.href = RENDER_ENDPOINT + query + '&download=1';
    }

    function debouncedQrUpdate() {
        clearTimeout(typingTimer);
        typingTimer = setTimeout(updateQrPreview, 400);
    }

    function selectQrColor(btnEl, hexColor) {
        selectedHexColor = hexColor;
        document.querySelectorAll('.swatch-dot').forEach(function (dot) {
            dot.classList.remove('active');
        });
        if (btnEl) btnEl.classList.add('active');
        updateQrPreview();
    }

    function copySubdomainLink() {
        const inputEl = document.getElementById('subdomainUrlInput');
        const copyBtn = document.getElementById('copyLinkBtn');
        const cleanUrl = normalizeUrl(inputEl ? inputEl.value : '');

        navigator.clipboard.writeText(cleanUrl).then(function () {
            if (copyBtn) {
                const originalText = copyBtn.textContent;
                copyBtn.textContent = 'Copied to Clipboard!';
                setTimeout(function () {
                    copyBtn.textContent = originalText;
                }, 1800);
            }
        });
    }

    window.updateQrPreview = updateQrPreview;
    window.debouncedQrUpdate = debouncedQrUpdate;
    window.selectQrColor = selectQrColor;
    window.copySubdomainLink = copySubdomainLink;

    document.addEventListener('DOMContentLoaded', updateQrPreview);
})();
