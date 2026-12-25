/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

/**
 * Dashboard TTDN: dữ liệu và biểu đồ do model `ttdn.overview.helper` cung cấp.
 *
 * Bộ lọc (gửi nguyên khối trong tham số `filters`):
 *   { granularity: 'day'|'month'|'year', date_from, date_to,
 *     category: { key: value }, dims: { cardKey: dimKey } }
 * Sau mỗi lần tải, trạng thái bộ lọc được đồng bộ lại từ `data.filterbar`
 * để phản ánh đúng miền ngày backend đã chuẩn hóa (kẹp tối đa bucket, đảo
 * ngày, giá trị danh mục không hợp lệ...).
 */
export class TtdnDashboard extends Component {
    static template = "ttdn_theme.Dashboard";
    static helperModel = "ttdn.overview.helper";
    static helperMethod = "get_overview_data";

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this._requestSeq = 0;
        this.state = proxy({
            data: null,
            loading: true,
            refreshing: false,
            error: null,
            filters: {
                granularity: "month",
                date_from: "",
                date_to: "",
                category: {},
                dims: {},
            },
        });
        onWillStart(async () => {
            await this.loadData();
        });
    }

    // ------------------------------------------------------------------
    // Tải dữ liệu & đồng bộ bộ lọc
    // ------------------------------------------------------------------
    clientFilters() {
        const filters = this.state.filters;
        return {
            granularity: filters.granularity || "month",
            date_from: filters.date_from || "",
            date_to: filters.date_to || "",
            category: { ...(filters.category || {}) },
            dims: { ...(filters.dims || {}) },
        };
    }

    syncFromFilterbar(filterbar) {
        if (!filterbar) {
            return;
        }
        const filters = this.state.filters;
        filters.granularity = filterbar.granularity || "month";
        filters.date_from = filterbar.date_from || "";
        filters.date_to = filterbar.date_to || "";
        const categories = {};
        for (const category of filterbar.categories || []) {
            categories[category.key] = category.value || "all";
        }
        filters.category = categories;
        filters.dims = { ...(filterbar.dims || {}) };
    }

    async loadData() {
        this._requestSeq += 1;
        const seq = this._requestSeq;
        if (this.state.data) {
            this.state.refreshing = true;
        } else {
            this.state.loading = true;
        }
        try {
            const data = await this.orm.call(
                this.constructor.helperModel,
                this.constructor.helperMethod,
                [this.clientFilters()]
            );
            if (seq !== this._requestSeq) {
                return;
            }
            this.state.data = data;
            this.state.error = null;
            this.syncFromFilterbar(data.filterbar);
        } catch (error) {
            if (seq !== this._requestSeq) {
                return;
            }
            const message =
                (error && error.message) ||
                (error && error.data && error.data.message) ||
                String(error);
            this.state.error = message;
        } finally {
            if (seq === this._requestSeq) {
                this.state.loading = false;
                this.state.refreshing = false;
            }
        }
    }

    get isBusy() {
        return !!(this.state.loading || this.state.refreshing);
    }

    get hasActiveFilters() {
        const data = this.state.data;
        const filterbar = data && data.filterbar;
        if (!filterbar) {
            return false;
        }
        if (filterbar.granularity !== "month" || filterbar.active_preset !== "this_year") {
            return true;
        }
        if ((filterbar.categories || []).some((category) => category.value !== "all")) {
            return true;
        }
        return Object.keys(filterbar.dims || {}).length > 0;
    }

    // ------------------------------------------------------------------
    // Sự kiện bộ lọc
    // ------------------------------------------------------------------
    async setGranularity(granularity) {
        if (this.isBusy) {
            return;
        }
        const filters = this.state.filters;
        if (!granularity || filters.granularity === granularity) {
            return;
        }
        filters.granularity = granularity;
        // Đổi mốc thời gian thì đưa khoảng ngày về mặc định của mốc mới.
        filters.date_from = "";
        filters.date_to = "";
        await this.loadData();
    }

    async applyPreset(preset) {
        if (!preset || this.isBusy) {
            return;
        }
        const filters = this.state.filters;
        if (filters.date_from === preset.from && filters.date_to === preset.to) {
            return;
        }
        filters.date_from = preset.from;
        filters.date_to = preset.to;
        await this.loadData();
    }

    async onDateChange(field, ev) {
        if (this.isBusy) {
            return;
        }
        const value = (ev.target && ev.target.value) || "";
        const filters = this.state.filters;
        if (filters[field] === value) {
            return;
        }
        filters[field] = value;
        await this.loadData();
    }

    async onCategoryChange(key, ev) {
        if (this.isBusy) {
            return;
        }
        const value = (ev.target && ev.target.value) || "all";
        const filters = this.state.filters;
        const category = filters.category || {};
        if (category[key] === value) {
            return;
        }
        filters.category = { ...category, [key]: value };
        await this.loadData();
    }

    async onDimChange(cardKey, ev) {
        if (this.isBusy) {
            return;
        }
        const value = ev.target && ev.target.value;
        if (!value) {
            return;
        }
        const dims = { ...(this.state.filters.dims || {}) };
        if (dims[cardKey] === value) {
            return;
        }
        dims[cardKey] = value;
        this.state.filters.dims = dims;
        await this.loadData();
    }

    async resetFilters() {
        if (this.isBusy) {
            return;
        }
        this.state.filters = {
            granularity: "month",
            date_from: "",
            date_to: "",
            category: {},
            dims: {},
        };
        await this.loadData();
    }

    async refresh() {
        if (this.isBusy) {
            return;
        }
        await this.loadData();
    }

    // ------------------------------------------------------------------
    // Điều hướng
    // ------------------------------------------------------------------
    async onAction(action) {
        if (!action || this.isBusy) {
            return;
        }
        if (action.action) {
            await this.actionService.doAction(action.action);
            return;
        }
        if (!action.model) {
            return;
        }
        if (action.view === "form" && action.resId) {
            await this.actionService.doAction({
                type: "ir.actions.act_window",
                res_model: action.model,
                res_id: action.resId,
                views: [[false, "form"]],
                target: "current",
            });
            return;
        }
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

    async onRow(row) {
        if (!row || !row.model || !row.resId) {
            return;
        }
        await this.onAction({ model: row.model, view: "form", resId: row.resId });
    }

    onRowKey(row, ev) {
        if (!row || !row.model || !row.resId) {
            return;
        }
        this.onKeyAction({ model: row.model, view: "form", resId: row.resId }, ev);
    }

    onNestedAction(action, ev) {
        if (ev && ev.stopPropagation) {
            ev.stopPropagation();
        }
        this.onAction(action);
    }

    onKeyAction(action, ev) {
        if (!action || !ev) {
            return;
        }
        if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            this.onAction(action);
        }
    }

    isRowClickable(row) {
        return !!(row && row.model && row.resId);
    }

    hasDims(card) {
        return !!(card && card.dims && card.dims.length > 1);
    }

    // ------------------------------------------------------------------
    // Hình học biểu đồ
    // ------------------------------------------------------------------
    getSparkPoints(values) {
        if (!values || values.length < 2) {
            return "";
        }
        const width = 64;
        const height = 22;
        const max = Math.max(...values);
        const min = Math.min(...values);
        const range = max - min || 1;
        const flat = max === min;
        return values
            .map((value, index) => {
                const x = (index * width) / (values.length - 1);
                const y = flat
                    ? height / 2
                    : height - 2 - ((value - min) / range) * (height - 5);
                return `${x.toFixed(1)},${y.toFixed(1)}`;
            })
            .join(" ");
    }

    /**
     * Chia đều nhãn trục hoành: giữ tối đa ~14 nhãn để không chồng chữ.
     * index 0 và index cuối luôn được hiển thị.
     */
    getLabelStep(count, maxLabels = 14) {
        if (!count || count <= maxLabels) {
            return 1;
        }
        return Math.ceil(count / maxLabels);
    }

    showLabel(index, count, step) {
        if (index === 0 || index === count - 1) {
            return true;
        }
        return index % step === 0;
    }

    /**
     * Dasharray/dashoffset cho từng lát donut (bán kính 45, chu vi 2πr).
     */
    getDonutSegments(segments) {
        if (!segments || !segments.length) {
            return [];
        }
        const circumference = 2 * Math.PI * 45;
        const total = segments.reduce((sum, segment) => sum + (segment.value || 0), 0) || 1;
        const gap = segments.length > 1 ? 1.2 : 0;
        let offset = 0;
        return segments.map((segment) => {
            const raw = ((segment.value || 0) / total) * circumference;
            const length = Math.max(raw - gap, 0.6);
            const result = {
                ...segment,
                dasharray: `${length.toFixed(1)} ${(circumference - length).toFixed(1)}`,
                dashoffset: (-offset).toFixed(1),
                tooltip: `${segment.label}: ${segment.display} (${segment.pct}%)`,
            };
            offset += raw;
            return result;
        });
    }

    getCenterSize(value) {
        const text = String(value === undefined || value === null ? "" : value);
        if (text.length > 7) {
            return 10.5;
        }
        if (text.length > 5) {
            return 12;
        }
        return 14;
    }

    /**
     * Điểm cho biểu đồ đường (hệ tọa độ phần trăm 0–100, trục y đảo).
     */
    getLineGeometry(points) {
        const list = points || [];
        if (!list.length) {
            return { polyline: "", area: "", dots: [], max: 0 };
        }
        const max = Math.max(...list.map((point) => point.value || 0), 1);
        const count = list.length;
        const step = this.getLabelStep(count);
        const dots = list.map((point, index) => {
            const ratio = Math.max(0, point.value || 0) / max;
            const x = count > 1 ? (index * 100) / (count - 1) : 50;
            const y = 98 - ratio * 96;
            return {
                ...point,
                x: +x.toFixed(3),
                y: +y.toFixed(3),
                active: (point.value || 0) > 0,
                clickable: !!point.action && (point.value || 0) > 0,
                showLabel: this.showLabel(index, count, step),
            };
        });
        const polyline = dots.map((dot) => `${dot.x},${dot.y}`).join(" ");
        const area = count > 1 ? `0,100 ${polyline} 100,100` : "";
        return { polyline, area, dots, max };
    }

    /**
     * Cột đơn (columns): bổ sung cờ active/clickable và nhãn trục thưa dần.
     */
    getColumnGeometry(points) {
        const list = points || [];
        const step = this.getLabelStep(list.length);
        const columns = list.map((point, index) => ({
            ...point,
            active: (point.value || 0) > 0,
            clickable: !!point.action && (point.value || 0) > 0,
            showLabel: this.showLabel(index, list.length, step),
        }));
        return { points: columns };
    }

    /**
     * Cột xếp chồng: quy đổi độ cao từng cột và từng lát về % theo cột cao nhất.
     */
    getStackGeometry(card) {
        const columns = (card && card.columns) || [];
        const max = Math.max(...columns.map((column) => column.total || 0), 1);
        const step = this.getLabelStep(columns.length);
        const out = columns.map((column, index) => {
            const total = column.total || 0;
            const segments = (column.segments || []).map((segment) => ({
                ...segment,
                height: total ? +((segment.value * 100) / total).toFixed(4) : 0,
                clickable: !!segment.action && segment.value > 0,
                tooltip: `${segment.label}: ${segment.display} (${segment.pct}%)`,
            }));
            return {
                ...column,
                total,
                segments,
                height: total ? +((total * 100) / max).toFixed(4) : 0,
                active: total > 0,
                clickable: !!column.action && total > 0,
                showLabel: this.showLabel(index, columns.length, step),
                tooltip: `${column.label}: ${column.display_total}`,
            };
        });
        return { columns: out, step };
    }
}

export class TtdnOverview extends TtdnDashboard {}

export class HrDashboard extends TtdnDashboard {
    static helperMethod = "get_hr_dashboard_data";
}

export class CrmDashboard extends TtdnDashboard {
    static helperMethod = "get_crm_dashboard_data";
}

export class VanBanDashboard extends TtdnDashboard {
    static helperMethod = "get_van_ban_dashboard_data";
}

registry.category("actions").add("ttdn_overview", TtdnOverview);
registry.category("actions").add("nhan_su_dashboard_action", HrDashboard);
registry.category("actions").add("crm_dashboard_action", CrmDashboard);
registry.category("actions").add("van_ban_dashboard_action", VanBanDashboard);
