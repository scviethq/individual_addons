/** @odoo-module **/

import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { enhancedButtons } from "@point_of_sale/app/generic_components/numpad/numpad";
import { patch } from "@web/core/utils/patch";

patch(PaymentScreen.prototype, {
    getNumpadButtons() {
        const b1 = this.pos.config.numpad_button_1 || 10;
        const b2 = this.pos.config.numpad_button_2 || 20;
        const b3 = this.pos.config.numpad_button_3 || 50;

        const formatNb = (val) => this.env.utils.formatCurrency(val, false);

        const b1Str = `+${b1}`;
        const b2Str = `+${b2}`;
        const b3Str = `+${b3}`;

        const colorClassMap = {
            [this.env.services.localization.decimalPoint]: "o_colorlist_item_color_transparent_6",
            Backspace: "o_colorlist_item_color_transparent_1",
            [b1Str]: "o_colorlist_item_color_transparent_10",
            [b2Str]: "o_colorlist_item_color_transparent_10",
            [b3Str]: "o_colorlist_item_color_transparent_10",
            "-": "o_colorlist_item_color_transparent_3",
        };

        const buttons = enhancedButtons().map((button) => {
            if (button.value === "+10") {
                return { ...button, text: `+${formatNb(b1)}`, value: b1Str };
            }
            if (button.value === "+20") {
                return { ...button, text: `+${formatNb(b2)}`, value: b2Str };
            }
            if (button.value === "+50") {
                return { ...button, text: `+${formatNb(b3)}`, value: b3Str };
            }
            return button;
        });

        return buttons.map((button) => ({
            ...button,
            class: `${colorClassMap[button.value] || ""}`,
        }));
    },

    numpadClickInput(buttonValue) {
        const b1Str = `+${this.pos.config.numpad_button_1 || 10}`;
        const b2Str = `+${this.pos.config.numpad_button_2 || 20}`;
        const b3Str = `+${this.pos.config.numpad_button_3 || 50}`;

        if ([b1Str, b2Str, b3Str].includes(buttonValue)) {
            const buffer = this.numberBuffer;
            if (buffer) {
                // NumberBuffer requires to manually update because ALLOWED_KEYS blocks it
                buffer._updateBuffer(buttonValue);
                if (buffer.config && buffer.config.triggerAtInput) {
                    buffer.config.triggerAtInput({
                        buffer: buffer.state.buffer,
                        key: buttonValue,
                    });
                }
            }
            return;
        }
        // Fallback for native keys
        this.numberBuffer.sendKey(buttonValue);
    }
});
