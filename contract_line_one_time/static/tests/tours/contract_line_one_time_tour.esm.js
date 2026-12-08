/* Copyright 2026 bosd
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl). */
import {registry} from "@web/core/registry";
import {stepUtils} from "@web_tour/tour_utils";

registry.category("web_tour.tours").add("contract_line_one_time_section", {
    steps: () => [
        {
            content: "Open the section menu",
            trigger: ".o_list_section_options button",
            run: "click",
        },
        {
            content: "Mark the section to be invoiced once",
            trigger: ".o-dropdown-item:contains('Invoice Once')",
            run: "click",
        },
        {
            content: "Open the section menu again",
            trigger: ".o_list_section_options button",
            run: "click",
        },
        {
            content: "The section is marked",
            trigger: ".o-dropdown-item:contains('Invoice Once') i.fa-check-square-o",
        },
        {
            content: "Close the section menu",
            trigger: ".o_list_section_options button",
            run: "click",
        },
        ...stepUtils.saveForm(),
        {
            content: "Open the section menu to add a line",
            trigger: ".o_list_section_options button",
            run: "click",
        },
        {
            content: "Add a line in the section",
            trigger: ".o-dropdown-item:contains('Add a line')",
            run: "click",
        },
        {
            content: "The new line is marked to be invoiced once",
            trigger:
                ".o_selected_row:not(.o_is_line_section) .o_field_widget[name=is_one_time] input:checked",
        },
        ...stepUtils.discardForm(),
    ],
});
