/** @odoo-module **/

import { Component, onPatched, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

/**
 * Widget chatbot TTDN (Gemini) — nút nổi ở mọi màn hình backend.
 * Mọi kiểm tra quyền đều do server (`ttdn.chatbot.helper`) thực hiện;
 * widget chỉ hiển thị câu trả lời và các nút mở màn hình mà server trả về.
 */
export class TtdnChatbot extends Component {
    static template = "ttdn_theme.Chatbot";
    static helperModel = "ttdn.chatbot.helper";

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.state = proxy({
            open: false,
            input: "",
            sending: false,
            status: null,
            messages: [
                {
                    role: "assistant",
                    content:
                        "Xin chào! Tôi là trợ lý TTDN. Tôi chỉ tra cứu dữ liệu mà vai trò của bạn được xem — cứ hỏi tôi, ví dụ số văn bản chờ duyệt, tình hình khách hàng hay quỹ lương.",
                    actions: [],
                },
            ],
        });
        onWillStart(async () => {
            try {
                this.state.status = await this.orm.call(
                    this.constructor.helperModel,
                    "get_chatbot_status",
                    []
                );
            } catch (error) {
                this.state.status = { configured: false, roles: [] };
            }
        });
        onPatched(() => {
            const el = document.querySelector(".ttdn-chatbot-messages");
            if (el) {
                el.scrollTop = el.scrollHeight;
            }
        });
    }

    get canSend() {
        return !this.state.sending && !!(this.state.input || "").trim();
    }

    get suggestions() {
        return [
            "Tóm tắt số liệu năm nay",
            "Còn bao nhiêu phiếu chờ duyệt?",
            "Tìm văn bản gần đây",
            "Quỹ lương tháng này thế nào?",
        ];
    }

    toggle() {
        this.state.open = !this.state.open;
    }

    close() {
        this.state.open = false;
    }

    onInput(ev) {
        this.state.input = ev.target.value;
    }

    onKeyDown(ev) {
        if (ev.key === "Enter" && !ev.shiftKey) {
            ev.preventDefault();
            this.send();
        } else if (ev.key === "Escape") {
            this.close();
        }
    }

    async send(text) {
        const question = (typeof text === "string" ? text : this.state.input || "").trim();
        if (!question || this.state.sending) {
            return;
        }
        this.state.messages.push({ role: "user", content: question, actions: [] });
        this.state.input = "";
        this.state.sending = true;
        const history = this.state.messages
            .slice(-12)
            .map((m) => ({ role: m.role, content: m.content }));
        try {
            const res = await this.orm.call(
                this.constructor.helperModel,
                "ask",
                [history]
            );
            this.state.messages.push({
                role: "assistant",
                content: (res && res.answer) || "Tôi chưa tra được thông tin cho câu hỏi này.",
                actions: (res && res.actions) || [],
            });
            if (res && typeof res.configured !== "undefined") {
                this.state.status = {
                    ...(this.state.status || {}),
                    configured: res.configured,
                };
            }
        } catch (error) {
            const message =
                (error && error.message) ||
                (error && error.data && error.data.message) ||
                String(error);
            this.state.messages.push({
                role: "assistant",
                content: "Không gửi được câu hỏi lúc này: " + message,
                actions: [],
            });
        } finally {
            this.state.sending = false;
        }
    }

    async onAction(action) {
        if (!action) {
            return;
        }
        this.close();
        if (action.view === "form" && action.resId && action.model) {
            await this.actionService.doAction({
                type: "ir.actions.act_window",
                res_model: action.model,
                res_id: action.resId,
                views: [[false, "form"]],
                target: "current",
            });
            return;
        }
        if (action.model) {
            await this.actionService.doAction({
                type: "ir.actions.act_window",
                res_model: action.model,
                views: [
                    [false, action.view === "form" ? "form" : "list"],
                    [false, "form"],
                ],
                domain: action.domain || [],
                target: "current",
            });
        }
    }
}

export const systrayItem = { Component: TtdnChatbot };

registry.category("systray").add("ttdn_chatbot", systrayItem, { sequence: 95 });
