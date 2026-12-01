(function () {
    const bodyEl = document.body;
    const SLUG = bodyEl.getAttribute('data-tenant-slug') || 'farm_project';
    const WHATSAPP_PHONE = bodyEl.getAttribute('data-whatsapp-phone') || '';
    const BUSINESS_NAME = bodyEl.getAttribute('data-business-name') || 'Farm Store';
    const STORAGE_KEY = 'farm_cart_' + SLUG;

    let farmCart = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');

    function saveCart() {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(farmCart));
        renderCartUI();
    }

    function addToFarmCart(id, name, price, unit, category) {
        const existing = farmCart.find(function (item) { return item.id === id; });
        if (existing) {
            existing.qty += 1;
        } else {
            farmCart.push({
                id: id,
                name: name,
                price: parseFloat(price),
                unit: unit,
                category: category,
                qty: 1
            });
        }
        saveCart();
        toggleCartDrawer(true);
    }

    function updateItemQty(id, delta) {
        const idx = farmCart.findIndex(function (item) { return item.id === id; });
        if (idx > -1) {
            farmCart[idx].qty += delta;
            if (farmCart[idx].qty <= 0) {
                farmCart.splice(idx, 1);
            }
            saveCart();
        }
    }

    function toggleCartDrawer(open) {
        const drawer = document.getElementById('cartDrawer');
        const backdrop = document.getElementById('cartBackdrop');
        if (drawer) {
            if (open) drawer.classList.add('open');
            else drawer.classList.remove('open');
        }
        if (backdrop) {
            backdrop.style.display = open ? 'block' : 'none';
        }
    }

    function renderCartUI() {
        const container = document.getElementById('cartItemsContainer');
        const badge = document.getElementById('cartBadgeCount');
        const totalEl = document.getElementById('cartTotalDisplay');

        if (!container || !badge || !totalEl) return;

        let totalQty = 0;
        let totalCost = 0;

        if (farmCart.length === 0) {
            container.innerHTML = '<p style="text-align:center; color:var(--text-muted); padding:40px 10px; font-size:13px;">Your harvest basket is empty. Browse our Farm Products, Native Cloths, or Export packs to add items.</p>';
            badge.textContent = '0';
            totalEl.textContent = '₦0';
            return;
        }

        container.innerHTML = farmCart.map(function (item) {
            totalQty += item.qty;
            const subtotal = item.price * item.qty;
            totalCost += subtotal;
            return (
                '<div class="cart-item-row">' +
                    '<div style="flex:1;">' +
                        '<strong style="font-size:13px; display:block;">' + item.name + '</strong>' +
                        '<small style="color:var(--text-muted); font-size:11px;">' + item.unit + ' • ₦' + item.price.toLocaleString() + '</small>' +
                    '</div>' +
                    '<div style="display:flex; align-items:center; gap:6px;">' +
                        '<button type="button" onclick="updateItemQty(' + item.id + ', -1)" style="width:24px; height:24px; border:1px solid #cbd5e1; background:#fff; border-radius:4px; cursor:pointer;">-</button>' +
                        '<span style="font-size:13px; font-weight:700;">' + item.qty + '</span>' +
                        '<button type="button" onclick="updateItemQty(' + item.id + ', 1)" style="width:24px; height:24px; border:1px solid #cbd5e1; background:#fff; border-radius:4px; cursor:pointer;">+</button>' +
                    '</div>' +
                '</div>'
            );
        }).join('');

        badge.textContent = totalQty;
        totalEl.textContent = '₦' + totalCost.toLocaleString();
    }

   function checkoutViaWhatsApp() {
    if (farmCart.length === 0) {
        alert('Please add at least one item to your basket first.');
        return;
    }

    let cleanPhone = WHATSAPP_PHONE.replace(/[^0-9]/g, '');
    if (!cleanPhone) {
        alert('WhatsApp order number has not been configured in Admin yet.');
        return;
    }

    // Convert Nigerian local format (080...) to international format (23480...)
    if (cleanPhone.startsWith('0') && cleanPhone.length === 11) {
        cleanPhone = '234' + cleanPhone.slice(1);
    }

    const destEl = document.getElementById('deliveryDestinationSelect');
    const destination = destEl ? destEl.value : 'Lagos Local Delivery';
    let total = 0;
    let lines = ['Hello *' + BUSINESS_NAME + '*, I would like to place an order:\n'];

    farmCart.forEach(function (item, i) {
        const sub = item.price * item.qty;
        total += sub;
        lines.push((i + 1) + '. *' + item.name + '* (' + item.unit + ') x' + item.qty + ' = ₦' + sub.toLocaleString());
    });

    lines.push('\n*Estimated Total:* ₦' + total.toLocaleString());
    lines.push('*Delivery Option:* ' + destination);
    lines.push('\nPlease confirm availability and delivery details.');

    const message = encodeURIComponent(lines.join('\n'));
   const waUrl = 'https://wa.me/' + cleanPhone + '?text=' + encodeURIComponent(lines.join('\n'));
window.open(waUrl, '_blank', 'noopener,noreferrer');

}

    window.addToFarmCart = addToFarmCart;
    window.updateItemQty = updateItemQty;
    window.toggleCartDrawer = toggleCartDrawer;
    window.checkoutViaWhatsApp = checkoutViaWhatsApp;

    document.addEventListener('DOMContentLoaded', renderCartUI);
})();
