/** @odoo-module **/

import { registry } from "@web/core/registry";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { useService } from "@web/core/utils/hooks";
import { Component } from "@odoo/owl";

class MrpOnboardingWidget extends Component {
    static template = "mrp.Onboarding";
    static props = {
        ...standardWidgetProps,
    };
    setup() {
        this.action = useService("action");
        this.orm = useService("orm");
    }

    get recordOnboardingSteps() {
        const dataStr = this.props.record.data.onboarding_data;
        return dataStr ? JSON.parse(dataStr).steps : [];
    }

    async onboardingLinkClicked(step) {
        const action = await this.orm.call("onboarding.onboarding.step", step.action, [], {
            context: {
                scenario_id: this.props.record.resId,
            }
        });
        this.action.doAction(action);
    }
}

export const mrpOnboarding = {
    component: MrpOnboardingWidget,
}

registry.category("view_widgets").add("mrp_onboarding", mrpOnboarding);
