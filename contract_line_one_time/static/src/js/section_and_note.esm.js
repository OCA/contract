/* Copyright 2026 bosd
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl). */
import {SectionAndNoteListRenderer} from "@account/components/section_and_note_fields_backend/section_and_note_fields_backend";
import {patch} from "@web/core/utils/patch";

// Only lists that load is_one_time (the contract and template lines) get the
// "Invoice Once" entry in the section menu.
patch(SectionAndNoteListRenderer.prototype, {
    setup() {
        super.setup(...arguments);
        if (this.hasOneTimeField) {
            this.copyFields.push("is_one_time");
        }
    },

    get hasOneTimeField() {
        return "is_one_time" in this.props.list.activeFields;
    },

    getInsertLineContext(record, addSubSection) {
        const context = super.getInsertLineContext(...arguments);
        if (this.hasOneTimeField && !addSubSection && record.data.is_one_time) {
            context.default_is_one_time = true;
        }
        return context;
    },

    async toggleOneTime(record) {
        await record.update({is_one_time: !record.data.is_one_time});
    },
});
