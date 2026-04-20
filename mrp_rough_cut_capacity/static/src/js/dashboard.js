/** @odoo-module **/

import { Component, useState, onWillStart, onMounted, onWillUnmount } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";

export class RccpDashboardAction extends Component {
    static template = "mrp_rough_cut_capacity.Dashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.action = this.props.action;
        
        // State management
        this.state = useState({
            loading: false,
            error: null,
            timeRange: 'current_year',
            intervalType: 'week',
            rccpData: null,
            chart: null,
        });

        // Chart reference
        this.chartRef = null;
        this.chartInstance = null;

        // Load initial data
        onWillStart(async () => {
            await this.fetchData();
        });

        // Initialize chart after mount
        onMounted(async () => {
            if (this.state.rccpData) {
                await this.renderChart();
            }
        });

        // Cleanup chart on unmount
        onWillUnmount(() => {
            this.destroyChart();
        });
    }

    /**
     * Fetch RCCP data from backend
     */
    async fetchData() {
        this.state.loading = true;
        this.state.error = null;

        try {
            const result = await rpc('/web/dataset/call_kw', {
                model: 'rccp.analysis',
                method: 'calculate_rccp_data',
                args: [this.state.timeRange, this.state.intervalType],
                kwargs: {},
            });

            this.state.rccpData = result;
            this.state.loading = false;

            // Render chart after data is loaded
            if (this.chartRef) {
                await this.renderChart();
            }
        } catch (error) {
            console.error('Error fetching RCCP data:', error);
            this.state.error = error.message || _t('Error loading data');
            this.state.loading = false;
        }
    }

    /**
     * Handle fetch button click
     */
    async onFetchClick() {
        await this.fetchData();
    }

    /**
     * Handle time range change
     */
    onTimeRangeChange(ev) {
        this.state.timeRange = ev.target.value;
    }

    /**
     * Handle interval type change
     */
    onIntervalTypeChange(ev) {
        this.state.intervalType = ev.target.value;
    }

    /**
     * Render Chart.js bar chart
     */
    async renderChart() {
        if (!this.state.rccpData || !this.chartRef) {
            return;
        }

        // Wait for Chart.js to load if not available
        if (!window.Chart) {
            await new Promise(resolve => setTimeout(resolve, 100));
            if (!window.Chart) {
                this.state.error = _t('Chart.js library is not available');
                return;
            }
        }

        // Destroy existing chart
        this.destroyChart();

        // Prepare chart data
        const chartData = this.prepareChartData();

        // Wait for canvas to be ready
        await new Promise(resolve => setTimeout(resolve, 100));

        const ctx = this.chartRef.getContext('2d');
        
        this.chartInstance = new window.Chart(ctx, {
            type: 'bar',
            data: chartData,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: _t('Capacity vs Demand'),
                    },
                    legend: {
                        display: true,
                        position: 'top',
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                    },
                },
                scales: {
                    x: {
                        stacked: false,
                    },
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: _t('Hours'),
                        },
                    },
                },
            },
        });
    }

    /**
     * Prepare data for Chart.js
     */
    prepareChartData() {
        if (!this.state.rccpData || !this.state.rccpData.data) {
            return { labels: [], datasets: [] };
        }

        const intervals = [];
        const availableHours = [];
        const requiredHours = [];
        const workcenterNames = new Set();

        // Collect all workcenter names and prepare data
        this.state.rccpData.data.forEach(interval => {
            intervals.push(interval.interval);
            
            interval.workcenters.forEach(wc => {
                workcenterNames.add(wc.workcenter_name);
            });
        });

        // Aggregate data by interval
        const aggregatedData = {};
        intervals.forEach(interval => {
            aggregatedData[interval] = {
                available: 0,
                required: 0,
            };
        });

        this.state.rccpData.data.forEach(interval => {
            interval.workcenters.forEach(wc => {
                aggregatedData[interval.interval].available += wc.available_hours;
                aggregatedData[interval.interval].required += wc.required_hours;
            });
        });

        // Prepare datasets
        intervals.forEach(interval => {
            availableHours.push(aggregatedData[interval].available);
            requiredHours.push(aggregatedData[interval].required);
        });

        return {
            labels: intervals,
            datasets: [
                {
                    label: _t('Available Hours'),
                    data: availableHours,
                    backgroundColor: 'rgba(54, 162, 235, 0.5)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 1,
                },
                {
                    label: _t('Required Hours'),
                    data: requiredHours,
                    backgroundColor: 'rgba(255, 99, 132, 0.5)',
                    borderColor: 'rgba(255, 99, 132, 1)',
                    borderWidth: 1,
                },
            ],
        };
    }

    /**
     * Destroy chart instance
     */
    destroyChart() {
        if (this.chartInstance) {
            this.chartInstance.destroy();
            this.chartInstance = null;
        }
    }

    /**
     * Get table data for display
     */
    get tableData() {
        if (!this.state.rccpData || !this.state.rccpData.data) {
            return [];
        }

        const tableData = [];
        this.state.rccpData.data.forEach(interval => {
            interval.workcenters.forEach(wc => {
                tableData.push({
                    interval: interval.interval,
                    workcenter_name: wc.workcenter_name,
                    required_hours: wc.required_hours,
                    available_hours: wc.available_hours,
                    utilization: wc.utilization,
                    is_overload: wc.is_overload,
                });
            });
        });

        return tableData;
    }

    /**
     * Format number with 2 decimals
     */
    formatNumber(value) {
        return parseFloat(value).toFixed(2);
    }

    // Translation getters for template
    get labelTimeRange() {
        return _t('Time Range');
    }

    get labelCurrentYear() {
        return _t('Current Year');
    }

    get labelNextYear() {
        return _t('Next Year');
    }

    get labelCustom() {
        return _t('Custom');
    }

    get labelIntervalType() {
        return _t('Interval Type');
    }

    get labelWeekly() {
        return _t('Weekly');
    }

    get labelMonthly() {
        return _t('Monthly');
    }

    get labelLoading() {
        return _t('Loading...');
    }

    get labelFetchRecalculate() {
        return _t('Fetch & Recalculate');
    }

    get labelCapacityVsDemandChart() {
        return _t('Capacity vs Demand Chart');
    }

    get labelWorkCenterDetails() {
        return _t('Work Center Details');
    }

    get labelInterval() {
        return _t('Interval');
    }

    get labelWorkCenter() {
        return _t('Work Center');
    }

    get labelRequiredHours() {
        return _t('Required Hours');
    }

    get labelAvailableHours() {
        return _t('Available Hours');
    }

    get labelUtilization() {
        return _t('Utilization %');
    }

    get labelLoadingRccpData() {
        return _t('Loading RCCP data...');
    }

    get labelNoDataAvailable() {
        return _t('No data available. Click Fetch & Recalculate to load data.');
    }
}

registry.category("actions").add("rccp_dashboard_action", RccpDashboardAction);
