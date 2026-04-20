import { PlanningGanttRenderer } from "@planning/views/planning_gantt/planning_gantt_renderer";

/**
 * Lấy thông tin để hiển thị trong tooltip khi hover
 * @param {Object} pill - Pill object
 * @returns {String} Tooltip text
 */
function getTooltipInfo(pill) {
    const { record } = pill;
    const tooltipParts = [];
    
    // Tên của planning.slot hoặc record
    if (record.name) {
        tooltipParts.push(`Tên: ${record.name}`);
    }
    
    // Employee name nếu có
    if (record.employee_id && record.employee_id[1]) {
        tooltipParts.push(`Nhân viên: ${record.employee_id[1]}`);
    }
    
    // Resource name nếu có
    if (record.resource_id && record.resource_id[1]) {
        tooltipParts.push(`Tài nguyên: ${record.resource_id[1]}`);
    }
    
    // Thời gian bắt đầu và kết thúc
    if (record.start_datetime && record.end_datetime) {
        const start = record.start_datetime.toLocaleString();
        const end = record.end_datetime.toLocaleString();
        tooltipParts.push(`Thời gian: ${start} - ${end}`);
    }
    
    // Allocated hours nếu có
    if (record.allocated_hours) {
        tooltipParts.push(`Giờ phân bổ: ${record.allocated_hours}h`);
    }
    
    // Allocated percentage nếu có
    if (record.allocated_percentage) {
        tooltipParts.push(`Phần trăm: ${record.allocated_percentage}%`);
    }
    
    return tooltipParts.join('\n') || pill.displayName || '';
}

// Patch PlanningGanttRenderer để thêm tooltip support
const originalEnrichPill = PlanningGanttRenderer.prototype.enrichPill;
PlanningGanttRenderer.prototype.enrichPill = function() {
    const pill = originalEnrichPill.apply(this, arguments);
    const { record } = pill;
    
    // Thêm thông tin tooltip cho pill
    pill.tooltipInfo = getTooltipInfo(pill);
    
    return pill;
};

// Thêm method getTooltipInfo vào PlanningGanttRenderer
PlanningGanttRenderer.prototype.getTooltipInfo = getTooltipInfo;

// Cập nhật pillTemplate để sử dụng template có tooltip
PlanningGanttRenderer.pillTemplate = "cev_aps2.PlanningGanttRenderer.Pill";

