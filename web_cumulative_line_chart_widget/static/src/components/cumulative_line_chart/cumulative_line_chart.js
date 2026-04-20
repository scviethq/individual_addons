/** @odoo-module **/

import { Component, onMounted, onWillUnmount, useEffect, useRef } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

/**
 * Component widget to display cumulative line chart
 * Input data: array of objects with structure {date, order_qty, scheduled_qty}
 */
export class CumulativeLineChartField extends Component {
    static template = "web_cumulative_line_chart_widget.CumulativeLineChartField";
    static props = {
        ...standardFieldProps,
    };

    setup() {
        this.canvasRef = useRef("canvas");
        this.chart = null;

        // Initialize chart when component is mounted
        onMounted(() => {
            this.renderChart();
        });

        // Destroy chart when component is unmounted
        onWillUnmount(() => {
            if (this.chart) {
                this.chart.destroy();
                this.chart = null;
            }
        });

        // Update chart when data changes
        useEffect(() => {
            this.updateChart();
        });
    }

    /**
     * Get data from field
     * Supports both JSON field and one2many field
     */
    get rawData() {
        const { record, name } = this.props;
        const value = record.data[name];
        const field = record.fields[name];
        
        if (!value) {
            return [];
        }

        // If it's a one2many field, get data from child records
        if (field.type === "one2many" || field.type === "many2many") {
            if (Array.isArray(value) && value.length > 0) {
                // Get data from child records through model
                const records = [];
                for (const recordId of value) {
                    try {
                        // Find child record in model root
                        const subRecord = record.model.root.data[recordId];
                        if (subRecord) {
                            records.push({
                                date: subRecord.date || null,
                                order_qty: subRecord.order_qty || 0,
                                scheduled_qty: subRecord.scheduled_qty || 0,
                            });
                        }
                    } catch (e) {
                        console.warn(`Cannot get data from record ${recordId}:`, e);
                    }
                }
                return records;
            }
            return [];
        }

        // If it's a JSON field or text field containing JSON
        if (typeof value === "string") {
            try {
                const parsed = JSON.parse(value);
                // Ensure result is an array
                return Array.isArray(parsed) ? parsed : [];
            } catch (e) {
                console.error("JSON parse error:", e);
                return [];
            }
        }

        // If it's an object or array directly
        if (Array.isArray(value)) {
            return value;
        }

        return [];
    }

    /**
     * Process and calculate cumulative data
     * - Group data by date
     * - Sum order_qty and scheduled_qty for each day
     * - Calculate cumulative values in ascending time order
     */
    get processedData() {
        const rawData = this.rawData;
        
        if (!rawData || rawData.length === 0) {
            return {
                labels: [],
                cumulativeOrderQty: [],
                cumulativeScheduledQty: [],
            };
        }

        // Step 1: Group data by date and calculate totals
        const dailyData = {};
        rawData.forEach(item => {
            const date = item.date;
            if (!date) return;

            if (!dailyData[date]) {
                dailyData[date] = {
                    date: date,
                    order_qty: 0,
                    scheduled_qty: 0,
                };
            }
            dailyData[date].order_qty += parseFloat(item.order_qty || 0);
            dailyData[date].scheduled_qty += parseFloat(item.scheduled_qty || 0);
        });

        // Step 2: Convert to array and sort by date ascending
        const sortedData = Object.values(dailyData).sort((a, b) => {
            return new Date(a.date) - new Date(b.date);
        });

        // Step 3: Calculate cumulative values
        let cumulativeOrderQty = 0;
        let cumulativeScheduledQty = 0;

        const labels = [];
        const cumulativeOrderQtyData = [];
        const cumulativeScheduledQtyData = [];

        sortedData.forEach(item => {
            cumulativeOrderQty += item.order_qty;
            cumulativeScheduledQty += item.scheduled_qty;

            // Format date for display
            const dateObj = new Date(item.date);
            const formattedDate = dateObj.toLocaleDateString('en-US', {
                day: '2-digit',
                month: '2-digit',
                year: 'numeric'
            });

            labels.push(formattedDate);
            cumulativeOrderQtyData.push(cumulativeOrderQty);
            cumulativeScheduledQtyData.push(cumulativeScheduledQty);
        });

        return {
            labels,
            cumulativeOrderQty: cumulativeOrderQtyData,
            cumulativeScheduledQty: cumulativeScheduledQtyData,
        };
    }

    /**
     * Render chart for the first time
     */
    async renderChart() {
        // Wait for Chart.js to load if not available
        if (!window.Chart) {
            // Try waiting a bit for Chart.js to load
            await new Promise(resolve => setTimeout(resolve, 100));
            if (!window.Chart) {
                console.error("Chart.js is not loaded. Please check again.");
                return;
            }
        }

        const canvas = this.canvasRef.el;
        if (!canvas) {
            return;
        }

        const ctx = canvas.getContext("2d");
        const data = this.processedData;

        // Chart configuration
        const config = {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [
                    {
                        label: 'Cumulative Order Quantity',
                        data: data.cumulativeOrderQty,
                        borderColor: 'rgb(75, 192, 192)',
                        backgroundColor: 'rgba(75, 192, 192, 0.2)',
                        tension: 0.1,
                        fill: false,
                    },
                    {
                        label: 'Cumulative Scheduled Quantity',
                        data: data.cumulativeScheduledQty,
                        borderColor: 'rgb(255, 99, 132)',
                        backgroundColor: 'rgba(255, 99, 132, 0.2)',
                        tension: 0.1,
                        fill: false,
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top',
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                    },
                    title: {
                        display: true,
                        text: 'Production Schedule Progress Chart (Cumulative)'
                    }
                },
                scales: {
                    x: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Date'
                        }
                    },
                    y: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Cumulative Quantity'
                        },
                        beginAtZero: true
                    }
                },
                interaction: {
                    mode: 'nearest',
                    axis: 'x',
                    intersect: false
                }
            }
        };

        // Create new chart
        this.chart = new window.Chart(ctx, config);
    }

    /**
     * Update chart when data changes
     */
    updateChart() {
        if (!this.chart) {
            this.renderChart();
            return;
        }

        const data = this.processedData;

        // Update data
        this.chart.data.labels = data.labels;
        this.chart.data.datasets[0].data = data.cumulativeOrderQty;
        this.chart.data.datasets[1].data = data.cumulativeScheduledQty;

        // Update chart
        this.chart.update();
    }

    /**
     * Check if there is data to display
     */
    get hasData() {
        const data = this.processedData;
        return data.labels && data.labels.length > 0;
    }
}

/**
 * Register widget to registry
 */
export const cumulativeLineChartField = {
    component: CumulativeLineChartField,
    displayName: "Cumulative Line Chart",
    supportedTypes: ["json", "text", "one2many", "many2many"],
    extractProps: (fieldInfo, dynamicInfo) => {
        return {};
    },
};

registry.category("fields").add("cumulative_line_chart", cumulativeLineChartField);

