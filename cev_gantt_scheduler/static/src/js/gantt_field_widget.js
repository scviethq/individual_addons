/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
// import { Field } from "@web/views/fields/field";
// import { TextField } from "@web/views/fields/text/text_field";
import { Component } from "@odoo/owl";
export class GanttFieldWidget extends Component {
    static template = "gantt_field_widget";
    static props = { ...standardFieldProps };

    setup() {
        super.setup(...arguments);
        this.notification = useService("notification");
        this.tasks = [];
        this.resources = [];
        this.makespan = 0;
        this.totalCost = 0;
        console.log('Gantt Widget - Setup called');
    }
    
    get value() {
        const rec = this.props?.record?.data || {};
        const fieldName = this.props?.name;
        return (fieldName && rec[fieldName]) ? rec[fieldName] : '{}';
    }
    
    set value(value) {
        this.props.record.update({ [this.props.name]: value });
    }
    
    get fieldComponentProps() {
        const props = super.fieldComponentProps;
        console.log('Gantt Widget - fieldComponentProps called');
        return props;
    }
    
    onMounted() {
        super.onMounted();
        console.log('Gantt Widget - onMounted called');
        this.parseData();
        this.renderGantt();
    }
    
    renderGantt() {
        if (this.el) {
            console.log('Gantt Widget - Rendering Gantt...');
            this.el.innerHTML = this.html;
            this.addEventListeners();
        }
    }
    
    addEventListeners() {
        // Toggle group button
        const toggleBtn = this.el.querySelector('#toggleGroupBtn');
        if (toggleBtn) {
            toggleBtn.addEventListener('click', () => {
                toggleBtn.classList.toggle('active');
                this.parseData();
                this.renderGantt();
            });
        }
        
        // Task drag and drop
        const tasks = this.el.querySelectorAll('.o_gantt_task');
        tasks.forEach(task => {
            task.addEventListener('dragstart', (e) => {
                e.dataTransfer.effectAllowed = 'move';
                e.dataTransfer.setData('text/html', task.dataset.taskId);
            });
            
            task.addEventListener('click', () => {
                console.log('Task clicked:', task.dataset.taskId);
            });
        });
        
        // Resource drop zones
        const resourceZones = this.el.querySelectorAll('.o_gantt_resource_tasks');
        resourceZones.forEach(zone => {
            zone.addEventListener('dragover', (e) => {
                e.preventDefault();
                e.dataTransfer.dropEffect = 'move';
            });
            
            zone.addEventListener('drop', (e) => {
                e.preventDefault();
                const taskId = e.dataTransfer.getData('text/html');
                const newResource = zone.dataset.resource;
                this.moveTaskToResource(taskId, newResource);
            });
        });
    }
    
    moveTaskToResource(taskId, newResource) {
        const task = this.tasks.find(t => t.task_id === taskId);
        if (task) {
            task.resource = newResource;
            this.updateFieldValue();
            this.renderGantt();
        }
    }
    
    parseData() {
        try {
            const jsonData = this.value || '{}';
            console.log('Gantt Widget - Raw data:', jsonData);
            const data = JSON.parse(jsonData);
            
            this.tasks = data.tasks || [];
            this.makespan = data.makespan || 0;
            this.totalCost = data.total_cost || 0;
            
            // Extract unique resources
            this.resources = [...new Set(this.tasks.map(t => t.resource))];
            
            console.log('Gantt Widget - Parsed data:', {
                tasks: this.tasks,
                resources: this.resources,
                makespan: this.makespan
            });
            
        } catch (error) {
            console.error('Error parsing Gantt data:', error);
            this.notification.add('Error parsing schedule data', { type: 'danger' });
        }
    }
    
    get html() {
        this.parseData();
        return `
            <div class="o_gantt_scheduler_widget">
                <div class="o_gantt_scheduler_header">
                    <h3 class="o_gantt_scheduler_title">Gantt Schedule</h3>
                    <div class="o_gantt_scheduler_controls">
                        <button class="o_gantt_scheduler_btn" id="toggleGroupBtn">
                            Group by Resource
                        </button>
                    </div>
                </div>
                
                <div class="o_gantt_scheduler_timeline">
                    <div class="o_gantt_timeline_header">
                        <div class="o_gantt_time_axis">
                            <div class="o_gantt_time_labels">
                                ${this.generateTimeLabels()}
                            </div>
                        </div>
                    </div>
                    
                    <div class="o_gantt_resources">
                        ${this.generateResourceRows()}
                    </div>
                </div>
                
                <div class="o_gantt_scheduler_info">
                    <div class="o_gantt_scheduler_stats">
                        <div class="o_gantt_scheduler_stat">
                            <span class="o_gantt_scheduler_stat_label">Tasks:</span>
                            <span class="o_gantt_scheduler_stat_value">${this.tasks.length}</span>
                        </div>
                        <div class="o_gantt_scheduler_stat">
                            <span class="o_gantt_scheduler_stat_label">Resources:</span>
                            <span class="o_gantt_scheduler_stat_value">${this.resources.length}</span>
                        </div>
                        <div class="o_gantt_scheduler_stat">
                            <span class="o_gantt_scheduler_stat_label">Makespan:</span>
                            <span class="o_gantt_scheduler_stat_value">${this.formatTime(this.makespan)}</span>
                        </div>
                    </div>
                    <div class="o_gantt_scheduler_instructions">
                        Drag tasks between resources • Click tasks for details
                    </div>
                </div>
            </div>
        `;
    }
    
    generateTimeLabels() {
        const maxTime = this.getMaxTime();
        let labels = '';
        for (let i = 0; i <= 10; i++) {
            const time = (i * maxTime) / 10;
            labels += `<div class="o_gantt_time_label"><span>${this.formatTime(time)}</span></div>`;
        }
        return labels;
    }
    
    generateResourceRows() {
        let rows = '';
        this.resources.forEach(resource => {
            const tasks = this.getTasksByResource(resource);
            rows += `
                <div class="o_gantt_resource_row">
                    <div class="o_gantt_resource_label">${resource}</div>
                    <div class="o_gantt_resource_tasks" data-resource="${resource}">
                        ${this.generateTasks(tasks)}
                    </div>
                </div>
            `;
        });
        return rows;
    }
    
    generateTasks(tasks) {
        let taskHtml = '';
        tasks.forEach((task, index) => {
            const style = this.getTaskStyle(task);
            const color = this.getTaskColor(index);
            taskHtml += `
                <div class="o_gantt_task" 
                     style="left: ${style.left}; width: ${style.width}; background-color: ${color};"
                     data-task-id="${task.task_id}"
                     draggable="true">
                    <div class="o_gantt_task_content">
                        <div class="o_gantt_task_name">${task.name}</div>
                        <div class="o_gantt_task_time">${this.formatTime(task.start)} - ${this.formatTime(task.end)}</div>
                        ${task.quantity_on_res ? `<div class="o_gantt_task_qty">Qty: ${task.quantity_on_res}</div>` : ''}
                    </div>
                </div>
            `;
        });
        return taskHtml;
    }
    
    getTaskStyle(task) {
        const maxTime = this.getMaxTime();
        const leftPercent = (task.start / maxTime) * 100;
        const widthPercent = ((task.end - task.start) / maxTime) * 100;
        
        return {
            left: `${leftPercent}%`,
            width: `${widthPercent}%`,
        };
    }
    
    getMaxTime() {
        return Math.max(...this.tasks.map(t => t.end), this.makespan, 1000);
    }
    
    formatTime(minutes) {
        const hours = Math.floor(minutes / 60);
        const mins = minutes % 60;
        return `${hours}:${mins.toString().padStart(2, '0')}`;
    }
    
    getTasksByResource(resource) {
        return this.tasks.filter(task => task.resource === resource);
    }
    
    getTaskColor(index) {
        const colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12', '#9b59b6', '#1abc9c'];
        return colors[index % colors.length];
    }
    
    updateFieldValue() {
        const updatedData = {
            tasks: this.tasks,
            makespan: this.makespan,
            total_cost: this.totalCost
        };
        
        this.value = JSON.stringify(updatedData, null, 2);
    }
}

// Register as a field widget
console.log('Gantt Widget - Registering widget...');
registry.category("fields").add("gantt_scheduler", { component: GanttFieldWidget });
console.log('Gantt Widget - Widget registered successfully');