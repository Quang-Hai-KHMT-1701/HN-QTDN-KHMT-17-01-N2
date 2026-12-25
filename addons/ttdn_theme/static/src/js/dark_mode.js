/** @odoo-module **/

import { Component, proxy } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { cookie } from "@web/core/browser/cookie";
import { registry } from "@web/core/registry";

/**
 * Nút chuyển chế độ sáng/tối trên thanh systray.
 * Odoo Community luôn tải bundle sáng; ttdn_theme đọc cookie `color_scheme`
 * ở phía server để tải bundle tối tương ứng.
 */
export class DarkModeToggle extends Component {
    static template = "ttdn_theme.DarkModeToggle";

    setup() {
        this.state = proxy({ dark: cookie.get("color_scheme") === "dark" });
    }

    toggle() {
        const dark = !this.state.dark;
        this.state.dark = dark;
        cookie.set("color_scheme", dark ? "dark" : "light");
        browser.location.reload();
    }
}

export const systrayItem = { Component: DarkModeToggle };

registry.category("systray").add("ttdn_dark_mode", systrayItem, { sequence: 90 });
