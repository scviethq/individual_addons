import { patch } from "@web/core/utils/patch";
import { PosStore } from "@point_of_sale/app/store/pos_store";

patch(PosStore.prototype, {
    async setup() {
        await super.setup(...arguments);

        // Make sure bus service is available before using onNotified
        if (this.bus) {
            this.bus.addEventListener("FINVIET_LATEST_RESPONSE", () => {
                const pendingLine = this.getPendingPaymentLine("finviet");
                if (pendingLine && pendingLine.payment_method_id.payment_terminal) {
                    pendingLine.payment_method_id.payment_terminal.handleFinVietStatusResponse();
                }
            });
        }
    },
});