/** @odoo-module */

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { GanttRenderer } from "@web_gantt/gantt_renderer";
import { ListRenderer } from "@web/views/list/list_renderer";

class ScheduleDashboardController extends Component {
    setup() {
        this.orm = useService("orm");
        this.state = useState({
            resources: [],
            tasks: [],
            schedules: []
        });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        const [resources, tasks, schedules] = await Promise.all([
            this.orm.searchRead("cev.aps.resource", [], ["name", "resource_type", "capacity"]),
            this.orm.searchRead("cev.aps.task", [], ["name", "skill_id", "planned_duration"]),
            this.orm.searchRead("cev.aps.schedule", [], [
                "name", "task_id", "resource_ids", "session_id",
                "start_datetime", "end_datetime", "state"
            ])
        ]);

        this.state.resources = resources;
        this.state.tasks = tasks;
        this.state.schedules = schedules;
    }
}

ScheduleDashboardController.template = "cev_aps.ScheduleDashboard";
ScheduleDashboardController.components = { GanttRenderer, ListRenderer };

// Định nghĩa client action
const ScheduleDashboardClientAction = {
    component: ScheduleDashboardController,
    target: 'current',
    displayName: 'Production Schedule Dashboard',
};

// Đăng ký client action vào registry
registry.category("actions").add("cev_aps_schedule_dashboard", ScheduleDashboardClientAction);

// Đăng ký component như một client action
registry.category("view_widgets").add("cev_aps_schedule_dashboard", ScheduleDashboardController); 