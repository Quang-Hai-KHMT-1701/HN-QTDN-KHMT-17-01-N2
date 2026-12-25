/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

/**
 * Trình duyệt thư mục văn bản: cây thư mục bên trái, danh sách văn bản bên phải.
 */
export class FolderExplorer extends Component {
    static template = "ttdn_theme.FolderExplorer";

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.state = proxy({ data: null, loading: true, selectedId: false });
        onWillStart(async () => {
            await this.load(false);
        });
    }

    async load(folderId) {
        this.state.loading = true;
        this.state.selectedId = folderId || false;
        this.state.data = await this.orm.call(
            "ttdn.overview.helper",
            "get_folder_explorer_data",
            [folderId || false]
        );
        this.state.loading = false;
    }

    async openDocument(row) {
        if (!row || !row.model || !row.resId) {
            return;
        }
        await this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: row.model,
            res_id: row.resId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    async createDocument() {
        await this.actionService.doAction("quan_ly_van_ban.action_van_ban_document");
    }
}

registry.category("actions").add("folder_explorer", FolderExplorer);
