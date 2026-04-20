/** @odoo-module **/

import { Component, useState, onWillStart, onMounted, onWillUnmount, useEffect } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

/**
 * Client Action Component to display generic cumulative line chart.
 * 
 * This component receives mapping through this.props.action.context and displays
 * a cumulative line chart for each group (dimension value).
 * 
 * Mapping context structure:
 * {
 *     'model': 'mrp.production',
 *     'domain': [('state', '=', 'confirmed')],
 *     'mapping': {
 *         'date_field': 'date_planned_start',
 *         'group_field': 'product_id',
 *         'group_label_field': 'product_id.name',
 *         'demand_field': 'product_qty',
 *         'planned_field': 'qty_produced'
 *     }
 * }
 */
export class CumulativeLineChartAction extends Component {
    static template = "web_cumulative_line_chart.CumulativeLineChartAction";
    static props = { ...standardActionServiceProps };

    setup() {
        this.action = this.props.action;
        
        // Get mapping from context
        const context = this.action.context || {};
        this.model = context.model || null;
        this.domain = context.domain || [];
        this.mapping = context.mapping || {};
        
        // State to manage data and charts
        this.state = useState({
            loading: false,
            error: null,
            rawData: [],
            processedData: {}, // { group_id: { group_label, dates, demand_cumulative, planned_cumulative } }
            charts: {}, // { group_id: Chart instance }
            chartsRendered: false, // Flag to avoid multiple renders
        });
        
        // Refs for canvas elements
        this.canvasRefs = {};
        
        // Load data when component is mounted
        onWillStart(async () => {
            await this.loadData();
        });
        
        // Render charts after DOM is mounted
        onMounted(() => {
            // Delay to ensure DOM is fully rendered
            setTimeout(() => {
                this.renderChartsIfReady();
            }, 300);
        });
        
        // Render charts when data changes (only when needed)
        useEffect(() => {
            // Only render if:
            // 1. Not loading
            // 2. No error
            // 3. Has rawData
            // 4. Charts not yet rendered or processedData has changed
            if (!this.state.loading && !this.state.error && 
                this.state.rawData.length > 0 && 
                Object.keys(this.state.processedData).length > 0 &&
                !this.state.chartsRendered) {
                // Delay to ensure DOM is rendered
                setTimeout(() => {
                    this.renderChartsIfReady();
                }, 300);
            }
        });
        
        // Cleanup charts when unmount
        onWillUnmount(() => {
            this.destroyAllCharts();
        });
    }

    /**
     * Load data from backend via RPC.
     * Uses mapping from context to call generic RPC method.
     */
    async loadData() {
        if (!this.model || !this.mapping.date_field || !this.mapping.group_field) {
            const errorMsg = "Missing required mapping configuration";
            this.state.error = errorMsg;
            return;
        }

        this.state.loading = true;
        this.state.error = null;

        try {
            const result = await rpc("/web/cumulative_line_chart/get_data", {
                model: this.model,
                domain: this.domain,
                mapping: this.mapping,
            });

            if (result.error) {
                this.state.error = result.error;
                this.state.loading = false;
                return;
            }

            this.state.rawData = result.data || [];
            this.state.loading = false;
        } catch (error) {
            this.state.error = error.message || "Failed to load data";
            this.state.loading = false;
        }
    }

    /**
     * Process raw data to calculate cumulative for each group.
     * 
     * Logic:
     * 1. Group data by group_id
     * 2. Sort by date within each group
     * 3. Calculate cumulative demand_qty and planned_qty
     */
    processData() {
        const processed = {};
        
        // Group data by group_id
        const groupedData = {};
        this.state.rawData.forEach(item => {
            const groupId = item.group_id;
            if (!groupedData[groupId]) {
                groupedData[groupId] = [];
            }
            groupedData[groupId].push(item);
        });
        
        // Process each group
        Object.keys(groupedData).forEach(groupId => {
            const groupData = groupedData[groupId];
            
            // Sort by date
            groupData.sort((a, b) => {
                return new Date(a.date) - new Date(b.date);
            });
            
            // Calculate cumulative values
            let cumulativeDemand = 0;
            let cumulativePlanned = 0;
            
            const dates = [];
            const demandCumulative = [];
            const plannedCumulative = [];
            
            groupData.forEach(item => {
                cumulativeDemand += item.demand_qty;
                cumulativePlanned += item.planned_qty;
                
                // Format date for display
                const dateObj = new Date(item.date);
                const formattedDate = dateObj.toLocaleDateString('vi-VN', {
                    day: '2-digit',
                    month: '2-digit',
                    year: 'numeric'
                });
                
                dates.push(formattedDate);
                demandCumulative.push(cumulativeDemand);
                plannedCumulative.push(cumulativePlanned);
            });
            
            // Store processed data
            processed[groupId] = {
                group_label: groupData[0].group_label,
                dates: dates,
                demand_cumulative: demandCumulative,
                planned_cumulative: plannedCumulative,
            };
        });
        
        this.state.processedData = processed;
    }

    /**
     * Render all charts for groups.
     * Each group will have its own chart.
     */
    async renderAllCharts() {
        // Wait for Chart.js to load if not available
        if (!window.Chart) {
            await new Promise(resolve => setTimeout(resolve, 100));
            if (!window.Chart) {
                this.state.error = "Chart.js library is not available";
                return;
            }
        }

        // Only destroy charts if already rendered before and need to re-render
        // But check if re-render is really needed
        if (this.state.chartsRendered && Object.keys(this.state.charts).length > 0) {
            // Check if any canvas elements still exist
            const groupIds = Object.keys(this.state.processedData);
            const existingCanvases = groupIds.filter(groupId => {
                const canvasId = `canvas_${groupId}`;
                return document.getElementById(canvasId) !== null;
            });
            
            // If all canvases still exist and count hasn't changed, no need to re-render
            if (existingCanvases.length === groupIds.length && 
                existingCanvases.length === Object.keys(this.state.charts).length) {
                return;
            }
            
            this.destroyAllCharts();
        }

        // Wait for DOM to render canvas elements
        // Try multiple times to ensure canvas elements are rendered
        let retries = 0;
        const maxRetries = 5;
        let allCanvasesFound = false;
        
        while (retries < maxRetries && !allCanvasesFound) {
            await new Promise(resolve => setTimeout(resolve, 200));
            
            const groupIds = Object.keys(this.state.processedData);
            const foundCanvases = groupIds.filter(groupId => {
                const canvasId = `canvas_${groupId}`;
                return document.getElementById(canvasId) !== null;
            });
            
            if (foundCanvases.length === groupIds.length) {
                allCanvasesFound = true;
            } else {
                retries++;
            }
        }

        // Render chart for each group
        const groupIds = Object.keys(this.state.processedData);
        
        let successCount = 0;
        for (const groupId of groupIds) {
            const success = await this.renderChart(groupId);
            if (success) {
                successCount++;
            } else {
                // Retry after a delay
                await new Promise(resolve => setTimeout(resolve, 500));
                const retrySuccess = await this.renderChart(groupId);
                if (retrySuccess) {
                    successCount++;
                }
            }
        }
        
        // Mark charts as rendered
        if (successCount > 0) {
            this.state.chartsRendered = true;
        }
    }

    /**
     * Render a chart for a specific group.
     * 
     * @param {number|string} groupId - ID of the group
     * @returns {boolean} True if chart was rendered successfully
     */
    async renderChart(groupId) {
        const groupData = this.state.processedData[groupId];
        if (!groupData) {
            return false;
        }

        // Get canvas element
        const canvasId = `canvas_${groupId}`;
        
        // Destroy existing chart if any
        if (this.state.charts[groupId]) {
            try {
                // Check if canvas element still exists before destroying
                const existingCanvas = document.getElementById(canvasId);
                if (existingCanvas) {
                    this.state.charts[groupId].destroy();
                }
            } catch (error) {
                // Ignore errors when destroying
            }
            delete this.state.charts[groupId];
        }

        let canvas = document.getElementById(canvasId);
        
        if (!canvas) {
            // Canvas not yet rendered in DOM, try again
            await new Promise(resolve => setTimeout(resolve, 100));
            canvas = document.getElementById(canvasId);
            
            if (!canvas) {
                return false;
            }
        }

        const ctx = canvas.getContext("2d");
        if (!ctx) {
            return false;
        }
        
        // Chart configuration
        const config = {
            type: 'line',
            data: {
                labels: groupData.dates,
                datasets: [
                    {
                        label: 'Cumulative Demand',
                        data: groupData.demand_cumulative,
                        borderColor: 'rgb(75, 192, 192)',
                        backgroundColor: 'rgba(75, 192, 192, 0.2)',
                        tension: 0.1,
                        fill: false,
                    },
                    {
                        label: 'Cumulative Planned',
                        data: groupData.planned_cumulative,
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
                        text: groupData.group_label || `Group ${groupId}`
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

        // Create chart instance
        try {
            const chart = new window.Chart(ctx, config);
            this.state.charts[groupId] = chart;
            return true;
        } catch (error) {
            return false;
        }
    }

    /**
     * Destroy all chart instances.
     * Check if canvas element still exists before destroying to avoid errors.
     */
    destroyAllCharts() {
        Object.keys(this.state.charts).forEach(groupId => {
            if (this.state.charts[groupId]) {
                try {
                    // Check if canvas element still exists in DOM
                    const canvasId = `canvas_${groupId}`;
                    const canvas = document.getElementById(canvasId);
                    
                    if (canvas) {
                        // Canvas still exists, destroy chart safely
                        this.state.charts[groupId].destroy();
                    }
                } catch (error) {
                    // Ignore errors when destroying
                }
            }
        });
        this.state.charts = {};
    }

    /**
     * Render charts if data is ready.
     * Check both rawData and DOM elements.
     */
    renderChartsIfReady() {
        if (this.state.loading || this.state.error) {
            return;
        }
        
        // If charts already rendered and data hasn't changed, don't render again
        if (this.state.chartsRendered && Object.keys(this.state.charts).length > 0) {
            return;
        }
        
        if (this.state.rawData.length > 0) {
            // Process data if not yet processed
            if (Object.keys(this.state.processedData).length === 0) {
                this.processData();
            }
            
            // Render charts after DOM is rendered
            // Use requestAnimationFrame to ensure DOM is rendered
            // Only render if charts not yet rendered
            if (!this.state.chartsRendered) {
                requestAnimationFrame(() => {
                    setTimeout(() => {
                        this.renderAllCharts();
                    }, 200);
                });
            }
        }
    }

    /**
     * Reload data and re-render charts.
     */
    async reload() {
        this.destroyAllCharts();
        this.state.processedData = {};
        this.state.rawData = [];
        this.state.chartsRendered = false; // Reset flag to allow re-render
        await this.loadData();
        // Render charts after data is loaded
        this.renderChartsIfReady();
    }

    /**
     * Check if there is data to display.
     */
    get hasData() {
        return Object.keys(this.state.processedData).length > 0;
    }

    /**
     * Get list of groups for rendering.
     */
    get groups() {
        return Object.keys(this.state.processedData).map(groupId => ({
            id: groupId,
            label: this.state.processedData[groupId].group_label,
        }));
    }
}

/**
 * Register client action to registry.
 * Tag name must match the tag in ir.actions.client record.
 * 
 * In Odoo 18, client action is registered directly as component class,
 * not as object wrapper like in previous versions.
 */
registry.category("actions").add("cumulative_line_chart_action", CumulativeLineChartAction);
