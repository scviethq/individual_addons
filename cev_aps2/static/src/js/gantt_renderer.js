/** @odoo-module **/

import { GanttRenderer } from "@web_gantt/gantt_renderer";

export class CevApsGanttRenderer extends GanttRenderer {
    static pillTemplate = "cev_aps2.GanttRenderer.Pill";
    /**
     * @override
     */
    enrichPill() {
        const pill = super.enrichPill(...arguments);
        const { record } = pill;
        
        // Thêm thông tin tooltip cho pill
        pill.tooltipInfo = this.getTooltipInfo(pill);
        
        return pill;
    }

    /**
     * Lấy thông tin để hiển thị trong tooltip khi hover
     * @param {Object} pill - Pill object
     * @returns {String} Tooltip text
     */
    getTooltipInfo(pill) {
        const { record } = pill;
        const tooltipParts = [];
        
        // Tên của record
        if (record.name) {
            tooltipParts.push(`Tên: ${record.name}`);
        } else if (pill.displayName) {
            tooltipParts.push(`Tên: ${pill.displayName}`);
        }
        
        // Thời gian bắt đầu và kết thúc nếu có
        if (record.date_start && record.date_stop) {
            const start = record.date_start.toLocaleString ? record.date_start.toLocaleString() : record.date_start;
            const stop = record.date_stop.toLocaleString ? record.date_stop.toLocaleString() : record.date_stop;
            tooltipParts.push(`Thời gian: ${start} - ${stop}`);
        }
        
        return tooltipParts.join('\n') || pill.displayName || '';
    }
}

