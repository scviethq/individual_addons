import { _t } from "@web/core/l10n/translation";
import { PaymentInterface } from "@point_of_sale/app/payment/payment_interface";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { serializeDateTime } from "@web/core/l10n/dates";
import { register_payment_method } from "@point_of_sale/app/store/pos_store";
import { QRPopup } from "@point_of_sale/app/utils/qr_code_popup/qr_code_popup";
import { ask } from "@point_of_sale/app/store/make_awaitable_dialog";
import { qrCodeSrc } from "@point_of_sale/utils";

const REQUEST_TIMEOUT = 10000;
const { DateTime } = luxon;

/**
 * Generate QR code image from VietQR text
 * Uses Odoo endpoint to generate QR code
 */
function generateQRCodeFromText(text, size = 300) {
    // Use qrCodeSrc to create QR code URL from text
    return qrCodeSrc(text, { size: size });
}

export class PaymentFinViet extends PaymentInterface {
    setup() {
        super.setup(...arguments);
        this.pollingTimeout = null;
        this.inactivityTimeout = null;
        this.queued = false;
        this.payment_stopped = false;
    }

    send_payment_request(cid) {
        super.send_payment_request(cid);
        return this._process_finviet(cid);
    }

    pending_finviet_line() {
        return this.pos.getPendingPaymentLine("finviet");
    }

    send_payment_cancel(order, cid) {
        super.send_payment_cancel(order, cid);
        return this._finviet_cancel();
    }

    _call_finviet(data, action) {
        return this.env.services.orm.silent
            .call("pos.payment.method", action, [[this.payment_method_id.id], data])
            .catch(this._handle_odoo_connection_failure.bind(this));
    }

    _handle_odoo_connection_failure(data = {}) {
        // handle timeout
        const line = this.pending_finviet_line();
        if (line) {
            line.set_payment_status("retry");
        }
        this._showError(
            _t(
                "Could not connect to the Odoo server, please check your internet connection and try again."
            )
        );

        return Promise.reject(data); // prevent subsequent onFullFilled's from being called
    }

    /**
     * Handle response from FinViet when sending payment/cancel request
     */
    async _finviet_handle_response(response) {
        const line = this.pending_finviet_line();
        if (response.error) {
            line.set_payment_status("force_done");
            this.payment_stopped
                ? this._showError(_t("Transaction failed due to inactivity"))
                : this._showError(response.error);
            if (response.status === "cancelled") {
                line.set_payment_status("retry");
            }
            this._removePaymentHandler(["transactionId", "referenceId"]);
            return Promise.resolve(false);
        }
        
        // Save transactionId and referenceId
        if (response.transactionId) {
            localStorage.setItem("transactionId", response.transactionId);
        }
        if (response.referenceId) {
            localStorage.setItem("referenceId", response.referenceId);
        }
        
        // Set waiting payment status
        line.set_payment_status("waitingCard");
        
        // If QR code exists, show QR code popup
        if (response.qrCode) {
            let qrCodeImage = response.qrCode;
            
            // If it's text (not converted yet), convert to QR code image URL
            if (!qrCodeImage.startsWith('data:image') && !qrCodeImage.startsWith('http')) {
                // Use qrCodeSrc to create QR code URL from text
                qrCodeImage = qrCodeSrc(qrCodeImage, { size: 300 });
            }
            
            const order = this.pos.get_order();
            
            // Show QR code popup
            // Popup will display QR code and can be closed
            // Polling will continue to check payment status
            ask(
                this.env.services.dialog,
                {
                    title: _t("FinViet Payment"),
                    line: line,
                    order: order,
                    qrCode: qrCodeImage,
                },
                {},
                QRPopup
            ).then((confirmed) => {
                // If user clicks "Cancel Payment" or closes popup
                if (!confirmed) {
                    // Cancel transaction when user cancels
                    this._finviet_cancel().then(() => {
                        line.set_payment_status("retry");
                        this._removePaymentHandler(["transactionId", "referenceId"]);
                    });
                }
                // If confirmed = true, do nothing
                // Polling will automatically detect successful status
            });
        }
        
        // Start polling to check payment status
        // Polling will continue even when popup is closed
        return this._waitForPaymentConfirmation();
    }

    _finviet_cancel() {
        const data = {
            transactionId: localStorage.getItem("transactionId"),
            referenceId: localStorage.getItem("referenceId")
        };
        return this._call_finviet(data, "finviet_cancel_payment_request").then((data) => {
            if (data.error) {
                this._showError(data.error);
                return Promise.resolve(false);
            }
            this._finviet_handle_response(data);
            return Promise.resolve(true);
        });
    }

    _process_finviet(cid) {
        const order = this.pos.get_order();
        const line = order.get_selected_paymentline();

        if (line.amount < 0) {
            this._showError(_t("Cannot process transactions with negative amount."));
            return Promise.resolve();
        }

        // Create unique referenceId for each API call
        // FinViet requires referenceId maximum 30 characters
        // Format: PREFIX_ORDERID_TIMESTAMP_RANDOM (max 30 characters)
        const orderId = order.name.replace(" ", "").replaceAll("-", "").toUpperCase().slice(0, 8); // Max 8 characters
        const referencePrefix = this.pos.config.name.replace(/\s/g, "").slice(0, 4).toUpperCase(); // 4 characters
        const timestamp = Date.now().toString().slice(-6); // Last 6 digits of timestamp
        const randomSuffix = Math.random().toString(36).substring(2, 5).toUpperCase(); // 3 random characters
        // Format: PREFIX_ORDER_TIMESTAMP_RANDOM = 4 + 1 + 8 + 1 + 6 + 1 + 3 = 24 characters (safe)
        const referenceId = `${referencePrefix}_${orderId}_${timestamp}_${randomSuffix}`.slice(0, 30);
        localStorage.setItem("referenceId", referenceId);
        
        const data = {
            amount: line.amount,
            referenceId: referenceId,
        };
        
        return this._call_finviet(data, "finviet_make_payment_request").then((data) => {
            return this._finviet_handle_response(data);
        });
    }

    /**
     * Polling
     * This method calls and handles status response from FinViet
     * Calls every 10 seconds until payment is resolved.
     */
    async _waitForPaymentConfirmation() {
        const paymentLine = this.pos.get_order().get_selected_paymentline();
        if (!paymentLine || paymentLine.payment_status == "retry") {
            return false;
        }
        
        const data = {
            transactionId: localStorage.getItem("transactionId"),
            referenceId: localStorage.getItem("referenceId")
        };
        
        this._stop_pending_payment().then(() => (this.payment_stopped = true));
        
        const finvietFetchPaymentStatus = async (resolve, reject) => {
            // Clear previous timeout before setting new timeout
            clearTimeout(this.pollingTimeout);

            // Within 90 seconds, inactivity will result in transaction cancellation and payment termination.
            if (this.payment_stopped) {
                this._finviet_cancel().then(() => {
                    paymentLine.set_payment_status("retry");
                    this.payment_stopped = false;
                });
                return resolve(false);
            }

            const response = await this._call_finviet(data, "finviet_fetch_payment_status");
            if (response.error) {
                return this._finviet_handle_response(response);
            }

            const resultStatus = response?.status;

            // Success statuses: success, paid, paid_processing
            if (resultStatus === "success" || resultStatus === "paid" || resultStatus === "paid_processing") {
                // Check referenceId matches
                if (response?.referenceId && response.referenceId !== localStorage.getItem("referenceId")) {
                    return this._finviet_handle_response({ error: _t("Reference ID mismatch") });
                }
                
                // Update payment information
                paymentLine.payment_method_authcode = response?.authCode || "";
                paymentLine.card_no = response?.cardLastFourDigit || "";
                paymentLine.payment_method_issuer_bank = response?.bankCode || "";
                paymentLine.payment_method_payment_mode = response?.paymentMode || "";
                paymentLine.card_type = response?.cardType || "";
                paymentLine.card_brand = response?.cardBrand || "";
                paymentLine.payment_ref_no = response?.referenceId || "";
                paymentLine.transaction_id = response?.transactionId || "";
                
                // Handle payment time
                if (response?.createdTime) {
                    paymentLine.payment_date = this._getPaymentDate(response.createdTime);
                }
                
                // Mark payment as successful
                paymentLine.set_payment_status("done");
                
                // Remove QR code from customer display if exists
                const order = this.pos.get_order();
                if (order.uiState.PaymentScreen?.qrPaymentData) {
                    delete order.uiState.PaymentScreen.qrPaymentData;
                }
                
                this._removePaymentHandler(["transactionId", "referenceId"]);
                return resolve(response);
            } 
            // Failed statuses: failed, timeout, cancelled
            else if (resultStatus === "failed" || resultStatus === "timeout" || resultStatus === "cancelled") {
                return this._finviet_handle_response({ 
                    error: response.error || _t("FinViet transaction failed"),
                    status: resultStatus
                });
            } 
            // Processing statuses: initial, processing - continue polling
            else if (resultStatus === "initial" || resultStatus === "processing") {
                this.pollingTimeout = setTimeout(
                    finvietFetchPaymentStatus,
                    REQUEST_TIMEOUT,
                    resolve,
                    reject
                );
            } 
            // Unknown status - continue polling
            else {
                this.pollingTimeout = setTimeout(
                    finvietFetchPaymentStatus,
                    REQUEST_TIMEOUT,
                    resolve,
                    reject
                );
            }
        };
        return new Promise(finvietFetchPaymentStatus);
    }

    _getPaymentDate(timeMillis) {
        const utcDate = timeMillis
            ? DateTime.fromMillis(timeMillis, { zone: "utc" })
            : DateTime.now();
        return serializeDateTime(utcDate);
    }

    _stop_pending_payment() {
        return new Promise((resolve) => (this.inactivityTimeout = setTimeout(resolve, 90000)));
    }

    _removePaymentHandler(payment_data) {
        payment_data.forEach((data) => {
            localStorage.removeItem(data);
        });
        clearTimeout(this.pollingTimeout);
        clearTimeout(this.inactivityTimeout);
        this.queued = this.payment_stopped = false;
    }

    _showError(error_msg, title) {
        this.env.services.dialog.add(AlertDialog, {
            title: title || _t("FinViet Error"),
            body: error_msg,
        });
    }

    /**
     * This method is called from pos_store when receiving notification from FinViet
     */
    async handleFinVietStatusResponse() {
        const notification = await this.env.services.orm.silent.call(
            "pos.payment.method",
            "get_latest_finviet_status",
            [[this.payment_method_id.id]]
        );

        if (!notification) {
            this._handle_odoo_connection_failure();
            return;
        }

        const line = this.pending_finviet_line();
        if (!line) {
            return;
        }

        const payment_status = notification.paymentStatus || notification.status;
        // Success statuses from FinViet
        const isPaymentSuccessful = payment_status === "success" || 
                                   payment_status === "paid" || 
                                   payment_status === "paid_processing";

        if (isPaymentSuccessful) {
            // Update payment information
            line.payment_method_authcode = notification.authCode || "";
            line.card_no = notification.cardLastFourDigit || "";
            line.payment_method_issuer_bank = notification.bankCode || "";
            line.payment_method_payment_mode = notification.paymentMode || "";
            line.card_type = notification.cardType || "";
            line.card_brand = notification.cardBrand || "";
            line.payment_ref_no = notification.referenceId || "";
            line.transaction_id = notification.transactionId || "";
            
            if (notification.createdTime) {
                line.payment_date = this._getPaymentDate(notification.createdTime);
            }

            line.set_payment_status("done");
        } else {
            const errorMsg = notification.message || _t("FinViet transaction failed");
            this._showError(errorMsg);
            line.set_payment_status("force_done");
        }
    }
}

register_payment_method("finviet", PaymentFinViet);
