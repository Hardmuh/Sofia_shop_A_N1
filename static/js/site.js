(function () {
    function getCookie(name) {
        const cookies = document.cookie ? document.cookie.split(';') : [];
        for (const cookie of cookies) {
            const item = cookie.trim();
            if (item.startsWith(name + '=')) {
                return decodeURIComponent(item.slice(name.length + 1));
            }
        }
        return '';
    }

    function updateCartCounters(count) {
        document.querySelectorAll('[data-cart-counter]').forEach((counter) => {
            counter.textContent = count;
            counter.classList.toggle('d-none', Number(count) <= 0);
        });
        const summaryCount = document.querySelector('[data-cart-summary-count]');
        if (summaryCount) summaryCount.textContent = count;
    }

    function refreshStepper(stepper, quantity) {
        const input = stepper.querySelector('[data-cart-qty]');
        const stock = Number(stepper.dataset.stock || 0);
        if (input) input.value = quantity;
        const minus = stepper.querySelector('[data-cart-minus]');
        const plus = stepper.querySelector('[data-cart-plus]');
        if (minus) minus.disabled = quantity <= 0;
        if (plus) plus.disabled = quantity >= stock;
    }

    async function sendCartQuantity(stepper, quantity) {
        const formData = new FormData();
        formData.append('quantity', quantity);
        const response = await fetch(stepper.dataset.url, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: formData
        });
        if (!response.ok) throw new Error('Ошибка обновления корзины');
        return response.json();
    }

    document.querySelectorAll('.js-cart-stepper').forEach((stepper) => {
        const input = stepper.querySelector('[data-cart-qty]');
        const minus = stepper.querySelector('[data-cart-minus]');
        const plus = stepper.querySelector('[data-cart-plus]');
        const stock = Number(stepper.dataset.stock || 0);
        let timer = null;

        async function setQuantity(nextQuantity) {
            nextQuantity = Math.max(0, Math.min(Number(nextQuantity) || 0, stock));
            refreshStepper(stepper, nextQuantity);
            stepper.classList.add('is-loading');
            try {
                const data = await sendCartQuantity(stepper, nextQuantity);
                const line = stepper.closest('[data-cart-line]');
                if (data.removed && line) {
                    line.remove();
                } else {
                    refreshStepper(stepper, data.quantity);
                    const totalNode = line ? line.querySelector('[data-line-total]') : null;
                    if (totalNode) totalNode.textContent = data.line_total;
                }
                const summaryTotal = document.querySelector('[data-cart-summary-total]');
                if (summaryTotal) summaryTotal.textContent = data.cart_total;
                updateCartCounters(data.cart_count);
                if (Number(data.cart_count) <= 0) window.location.reload();
            } finally {
                stepper.classList.remove('is-loading');
            }
        }

        if (minus) minus.addEventListener('click', () => setQuantity(Number(input.value) - 1));
        if (plus) plus.addEventListener('click', () => setQuantity(Number(input.value) + 1));
        if (input) input.addEventListener('input', () => {
            clearTimeout(timer);
            timer = setTimeout(() => setQuantity(input.value), 350);
        });
        refreshStepper(stepper, Number(input ? input.value : 0));
    });

    function syncDelivery() {
        const selected = document.querySelector('input[name="delivery_method"]:checked');
        const address = document.querySelector('[data-courier-address]');
        const wrapper = document.querySelector('[data-address-wrapper]');
        if (!selected || !address) return;
        const courier = selected.value === 'courier';
        address.disabled = !courier;
        address.required = courier;
        if (!courier) address.value = '';
        if (wrapper) wrapper.classList.toggle('is-disabled', !courier);
    }

    document.querySelectorAll('input[name="delivery_method"]').forEach((radio) => {
        radio.addEventListener('change', syncDelivery);
    });
    syncDelivery();

    document.querySelectorAll('input[type="file"]').forEach((input) => {
        input.addEventListener('change', () => {
            const file = input.files && input.files[0];
            if (!file || !file.type.startsWith('image/')) return;
            let preview = input.closest('p, .mb-3, .border, .card-body')?.querySelector('.upload-preview-live');
            if (!preview) {
                preview = document.createElement('img');
                preview.className = 'upload-preview-live';
                input.insertAdjacentElement('afterend', preview);
            }
            preview.src = URL.createObjectURL(file);
        });
    });

    const checkoutSuccessModal = document.querySelector('[data-show-checkout-success="true"]');
    if (checkoutSuccessModal && window.bootstrap) {
        const modal = new bootstrap.Modal(checkoutSuccessModal);
        modal.show();
    }

})();
