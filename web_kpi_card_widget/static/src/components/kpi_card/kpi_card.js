/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { formatFloat, formatMonetary } from "@web/views/fields/formatters";
import { useService } from "@web/core/utils/hooks";

export class KpiCardField extends Component {
    static template = "web_kpi_card_widget.KpiCardField";
    static props = {
        ...standardFieldProps,
        label: { type: String, optional: true },
        icon: { type: String, optional: true },
        colorClass: { type: String, optional: true },
        objectMethod: { type: String, optional: true },
    };

    setup() {
        this.orm = useService("orm");
    }

    /**
     * Get currencyId for monetary field
     */
    get currencyId() {
        const { record, name } = this.props;
        const field = record.fields[name];
        if (field.type !== "monetary") {
            return null;
        }
        const currencyField =
            field.currency_field || "currency_id";
        const currency = record.data[currencyField];
        return currency && (Array.isArray(currency) ? currency[0] : currency);
    }

    /**
     * Get formatted value based on field type
     */
    get formattedValue() {
        const { record, name } = this.props;
        const field = record.fields[name];
        const value = record.data[name];

        if (value === false || value === null || value === undefined) {
            return "0";
        }

        // Process based on field type
        if (field.type === "monetary") {
            return formatMonetary(value, {
                currencyId: this.currencyId,
                data: record.data,
                field: field,
                noSymbol: false,
            });
        } else if (field.type === "float") {
            return formatFloat(value, { digits: field.digits });
        } else if (field.type === "integer") {
            return formatFloat(value, { digits: [0, 0] });
        }

        return String(value);
    }

    /**
     * Get label from props or field string
     */
    get label() {
        return this.props.label || this.props.record.fields[this.props.name].string || this.props.name;
    }

    /**
     * Get icon from props, default is fa-chart-line
     */
    get icon() {
        return this.props.icon || "fa-chart-line";
    }

    /**
     * Get color class from props, default is bg-primary
     */
    get colorClass() {
        return this.props.colorClass || "bg-primary";
    }

    /**
     * Check if card has method configured
     */
    get hasMethod() {
        return !!this.props.objectMethod;
    }

    /**
     * Get CSS classes for card
     */
    get cardClasses() {
        const classes = [this.colorClass];
        if (this.hasMethod) {
            classes.push("kpi-card-clickable");
        }
        return classes.join(" ");
    }

    /**
     * Handle card click to execute Python method
     */
    async onClick() {
        if (!this.hasMethod) {
            return;
        }

        const { record } = this.props;
        const { resModel, resId } = record;

        if (!resId) {
            console.warn("Cannot execute method: record has no ID");
            return;
        }

        try {
            // Call Python method on the record
            await this.orm.call(resModel, this.props.objectMethod, [resId]);
            // Reload record to refresh data after method execution
            await record.load();
        } catch (error) {
            console.error(`Error executing method ${this.props.objectMethod}:`, error);
        }
    }
}

export const kpiCardField = {
    component: KpiCardField,
    displayName: "KPI Card",
    supportedTypes: ["float", "integer", "monetary"],
    extractProps: (fieldInfo, dynamicInfo) => {
        const { attrs, options } = fieldInfo;
        return {
            label: options?.label || attrs?.label,
            icon: options?.icon || attrs?.icon,
            colorClass: options?.color || attrs?.color || "bg-primary",
            objectMethod: options?.object_method || attrs?.object_method,
        };
    },
};

registry.category("fields").add("kpi_card", kpiCardField);

