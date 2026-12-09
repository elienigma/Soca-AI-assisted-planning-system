
// ==========================================
// GLOBAL UTILITIES AND STATE
// ==========================================

const $ = id => document.getElementById(id);

const number = value =>
    Number(value ?? 0).toLocaleString();

const money = value =>
    "RM " + Number(value ?? 0).toLocaleString(
        "en-MY",
        {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }
    );

let refreshing = false;
let detailsRefreshing = false;
let aiPanelsRefreshing = false;

let lastDraftId = null;
let currentApprovalDraft = null;

let decisionInProgress = false;
let replanInProgress = false;


// ==========================================
// API COMMUNICATION
// ==========================================

async function api(path, options = {}) {
    const response = await fetch(path, {
        ...options,
        signal: AbortSignal.timeout(45000)
    });

    const result = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof result.detail === "string"
                ? result.detail
                : `${path}: HTTP ${response.status}`
        );
    }

    return result;
}


// ==========================================
// GENERAL RENDERING FUNCTIONS
// ==========================================

function setText(id, value) {
    const element = $(id);

    if (element) {
        element.textContent = value;
    }
}


function renderTable(id, rows) {
    const body = $(id);

    if (!body) {
        return;
    }

    body.replaceChildren();

    for (const row of rows) {
        const tr = document.createElement("tr");

        for (const value of row) {
            const td = document.createElement("td");

            td.textContent = value ?? "--";

            tr.appendChild(td);
        }

        body.appendChild(tr);
    }
}


// ==========================================
// MACHINE AVAILABILITY
// ==========================================

function renderMachines(statuses) {
    const grid = $("machine-grid");

    grid.replaceChildren();

    for (const [station, status] of
         Object.entries(statuses || {})) {

        const card = document.createElement("div");

        card.className = "machine";

        const title = document.createElement("strong");

        title.textContent = station;

        const label = document.createElement("span");

        label.textContent = status;

        const state = String(status).toLowerCase();

        if (
            ["up", "down", "degraded"].includes(state)
        ) {
            label.className = state;
        }

        card.append(title, label);

        grid.appendChild(card);
    }
}


// ==========================================
// LOG RENDERING
// ==========================================

function renderLogs(id, entries) {
    const container = $(id);

    container.replaceChildren();

    for (const entry of entries) {
        const div = document.createElement("div");

        div.className = "log-entry";

        div.textContent = entry;

        container.appendChild(div);
    }
}


// ==========================================
// HISTORICAL FORECASTING
// ==========================================

function renderForecast(data) {
    renderTable(
        "suppliers-body",
        Object.entries(
            data.supplier_reliability || {}
        ).map(([supplier, item]) => [
            supplier,
            item.samples,
            (item.on_time_rate * 100).toFixed(1) + "%",
            Number(item.average_delay).toFixed(2)
                + " days"
        ])
    );

    const chart = $("forecast-chart");

    chart.replaceChildren();

    const items = Object.entries(
        data.daily_material_demand || {}
    ).sort(
        (a, b) => b[1] - a[1]
    ).slice(0, 10);

    const maximum = Math.max(
        1,
        ...items.map(item => item[1])
    );

    for (const [material, demand] of items) {
        const row = document.createElement("div");

        row.className = "forecast-row";

        const label = document.createElement("div");

        label.className = "forecast-label";

        label.textContent =
            `${material} — ` +
            `${Number(demand).toFixed(1)} units/day`;

        const track = document.createElement("div");

        track.className = "bar-track";

        const fill = document.createElement("div");

        fill.className = "bar-fill";

        fill.style.width =
            `${demand / maximum * 100}%`;

        track.appendChild(fill);

        row.append(label, track);

        chart.appendChild(row);
    }
}


// ==========================================
// HUMAN APPROVAL CONTROL STATE
// ==========================================

function updateApprovalControls() {
    const draft = currentApprovalDraft;

    const available = Boolean(
        draft &&
        draft.status === "draft" &&
        draft.state_fingerprint &&
        !draft.committed &&
        !decisionInProgress &&
        !replanInProgress
    );

    $("approve-button").disabled =
        !available ||
        Boolean(draft?.warnings?.length);

    $("reject-button").disabled =
        !available;

    $("replan-button").disabled =
        decisionInProgress || replanInProgress;

    $("audit-button").disabled =
        decisionInProgress;

    if (!draft) {
        setText(
            "approval-draft",
            "No current production draft available."
        );

        return;
    }

    setText(
        "approval-draft",
        `Draft #${draft.id} | ` +
        `Day ${draft.day} | ` +
        `Status: ${draft.status} | ` +
        `Runs: ${draft.after.runs} | ` +
        `Purchases: ${draft.after.purchases}`
    );
}


// ==========================================
// PRODUCTION DRAFT RENDERING
// ==========================================

function renderDraft(draft) {
    if (!draft || !draft.plan) {
        return;
    }

    const previousDraft = currentApprovalDraft;

    const draftChanged =
        !previousDraft ||
        previousDraft.id !== draft.id ||
        previousDraft.state_fingerprint !==
            draft.state_fingerprint ||
        previousDraft.status !== draft.status;

    lastDraftId = draft.id;

    currentApprovalDraft = draft;

    if (draftChanged) {
        clearDecisionExplanation(
            "Updating production decision explanation..."
        );
    }

    updateApprovalControls();

    setText(
        "runs",
        number(draft.after.runs)
    );

    setText(
        "units",
        number(draft.after.scheduled_units)
    );

    setText(
        "latency",
        (draft.latency_seconds * 1000).toFixed(1)
            + " ms"
    );

    setText(
        "draft-status",
        `Draft #${draft.id} | Day ${draft.day} | ` +
        `Trigger: ${draft.trigger} | ` +
        `Status: ${draft.status} | ` +
        `Committed: ${draft.committed}`
    );

    renderTable(
        "production-body",
        (draft.plan.runs || []).map(r => [
            r.order,
            r.station,
            number(r.qty)
        ])
    );

    renderTable(
        "purchases-body",
        (draft.plan.purchases || []).map(p => [
            p.material,
            p.supplier,
            number(p.qty),
            p.expedite ? "Yes" : "No"
        ])
    );

    renderTable(
        "comparison-body",
        Object.keys(draft.after).map(key => [
            key.replaceAll("_", " "),
            draft.before?.[key] ?? "--",
            draft.after[key],
            draft.changes?.[key] ?? "--"
        ])
    );

    setText(
        "warnings",
        draft.warnings?.length
            ? JSON.stringify(
                draft.warnings,
                null,
                2
            )
            : "No validation warnings."
    );
}


// ==========================================
// CLEAR UNAVAILABLE OR STALE DRAFT
// ==========================================

function clearDraft(message) {
    currentApprovalDraft = null;

    lastDraftId = null;

    setText("draft-status", message);

    setText("runs", "--");

    setText("units", "--");

    setText("latency", "--");

    renderTable("production-body", []);

    renderTable("purchases-body", []);

    renderTable("comparison-body", []);

    setText("warnings", "--");

    clearDecisionExplanation(
        "No current production draft available."
    );

    updateApprovalControls();
}


// ==========================================
// DASHBOARD REFRESH
// ==========================================

async function refreshDashboard() {
    if (
        refreshing ||
        decisionInProgress ||
        replanInProgress
    ) {
        return;
    }

    refreshing = true;

    try {
        const [
            briefing,
            report,
            realtime,
            ai
        ] = await Promise.all([
            api("/api/briefing"),
            api("/api/report"),
            api("/api/realtime/status"),
            api("/api/ai/status")
        ]);

        if (
            decisionInProgress ||
            replanInProgress
        ) {
            return;
        }

        setText(
            "connection",
            "Factory Online"
        );

        $("connection").className = "up";

        setText(
            "day",
            `${briefing.day} / ${briefing.last_day}`
        );

        setText(
            "cost",
            money(report.total_cost)
        );

        setText(
            "ontime",
            report.kpi?.on_time_pct !== undefined
                ? report.kpi.on_time_pct + "%"
                : "--"
        );

        renderMachines(
            briefing.station_status
        );

        setText(
            "realtime-status",
            `SSE: ${realtime.connected
                ? "Connected"
                : "Disconnected"}` +
            ` | Replans: ${realtime.replan_count}` +
            ` | Queue: ${realtime.queued_events}`
        );

        setText(
            "ai-provider",
            `Provider: ${ai.provider} | ` +
            `Model: ${ai.model}`
        );

        renderLogs(
            "inbox",
            (briefing.inbox || [])
                .slice(-20)
                .reverse()
                .map(m =>
                    `Day ${m.day} | ` +
                    `${m.from_ || "Factory"} | ` +
                    `${m.text}`
                )
        );

        if (realtime.latest_available) {
            const draft = await api(
                "/api/replan/latest"
            );

            if (
                decisionInProgress ||
                replanInProgress
            ) {
                return;
            }

            if (
                draft.day === briefing.day &&
                !briefing.finished
            ) {
                renderDraft(draft);

            } else {
                clearDraft(
                    "Previous draft is stale or scenario finished."
                );
            }

        } else {
            clearDraft(
                "Waiting for production draft..."
            );
        }

        setText("error", "");

    } catch (error) {
        setText(
            "connection",
            "Connection Error"
        );

        $("connection").className = "down";

        setText(
            "error",
            error.message
        );

        clearDraft(
            "Factory connection unavailable."
        );

    } finally {
        refreshing = false;
    }
}


// ==========================================
// MATERIALS, ORDERS AND HISTORY REFRESH
// ==========================================

async function refreshDetails() {
    if (detailsRefreshing) {
        return;
    }

    detailsRefreshing = true;

    try {
        const [
            materials,
            orders,
            forecast,
            history
        ] = await Promise.all([
            api("/api/materials"),
            api("/api/orders"),
            api("/api/forecast"),
            api("/api/replan/history")
        ]);

        renderTable(
            "materials-body",
            materials.map(m => [
                m.material,
                number(m.required),
                number(m.stock),
                number(m.on_order),
                number(m.incoming_7d),
                number(m.shortage)
            ])
        );

        renderTable(
            "orders-body",
            orders.map(o => [
                o.id,
                o.product,
                number(o.qty),
                o.due,
                money(o.penalty_per_day),
                JSON.stringify(o.wip)
            ])
        );

        renderForecast(forecast);

        renderLogs(
            "history",
            history.slice(-10).reverse().map(h =>
                `Draft #${h.id} | Day ${h.day} | ` +
                `${h.trigger} | ` +
                `${(h.latency_seconds * 1000).toFixed(1)} ms`
            )
        );

    } catch (error) {
        setText(
            "error",
            error.message
        );

    } finally {
        detailsRefreshing = false;
    }
}


// ==========================================
// MANUAL AI OPERATIONS ASSISTANT
// ==========================================

$("interpret-button").addEventListener(
    "click",
    async () => {
        const message =
            $("message").value.trim();

        if (!message) {
            setText(
                "ai-result",
                "Enter a message first."
            );

            return;
        }

        const button = $("interpret-button");

        button.disabled = true;

        setText(
            "ai-result",
            "Interpreting message..."
        );

        try {
            const result = await api(
                "/api/ai/interpret",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        message
                    })
                }
            );

            setText(
                "ai-result",
                JSON.stringify(result, null, 2)
            );

        } catch (error) {
            setText(
                "ai-result",
                error.message
            );

        } finally {
            button.disabled = false;
        }
    }
);


// ==========================================
// AUTOMATIC AI INBOX RENDERING
// ==========================================

function renderAIInbox(records) {
    const container = $("ai-inbox-records");

    if (!container) {
        return;
    }

    container.replaceChildren();

    if (!Array.isArray(records) || !records.length) {
        container.textContent =
            "No operational messages interpreted yet.";

        return;
    }

    for (const record of records.slice(-20).reverse()) {

        const card = document.createElement("div");

        card.className = "ai-inbox-card";


        // MESSAGE IDENTIFICATION

        const title = document.createElement("h4");

        title.textContent =
            `${record.message_id || "Message"} | ` +
            `Day ${record.day ?? "--"} | ` +
            `${record.source || "Factory"}`;


        // ORIGINAL FACTORY MESSAGE

        const original = document.createElement("p");

        original.textContent =
            `Original message: ${record.message}`;

        card.append(title, original);


        // INTERPRETATION ERROR

        if (record.status === "error") {
            const error = document.createElement("p");

            error.className = "danger";

            error.textContent =
                `Interpretation failed: ${record.error}`;

            card.appendChild(error);

            container.appendChild(card);

            continue;
        }


        // STRUCTURED AI INTERPRETATION

        const interpretation =
            record.interpretation || {};

        const event =
            interpretation.event || {};


        // AI SUMMARY

        const summary = document.createElement("p");

        summary.textContent =
            `AI summary: ${event.summary || "--"}`;


        // EVENT CLASSIFICATION

        const classification =
            document.createElement("p");

        classification.textContent =
            `Event: ${event.event_type || "--"}`;


        // AFFECTED MACHINE

        const station = document.createElement("p");

        station.textContent =
            `Affected station: ${event.station || "--"}`;


        // AFFECTED MATERIAL

        const material = document.createElement("p");

        material.textContent =
            `Affected material: ${event.material || "--"}`;


        // EXPECTED DISRUPTION DURATION

        const duration = document.createElement("p");

        duration.textContent =
            `Reported duration: ${
                event.duration_days != null
                    ? event.duration_days + " days"
                    : "Not specified"
            }`;


        // MODEL-REPORTED CONFIDENCE

        const confidence =
            document.createElement("p");

        confidence.textContent =
            "Model-reported confidence: " +
            (
                event.confidence != null
                    ? `${(event.confidence * 100).toFixed(1)}%`
                    : "Not available"
            );


        // AI PERFORMANCE AND TOKEN USAGE

        const provider =
            document.createElement("p");

        provider.className = "muted";

        const latency =
            interpretation.latency_seconds != null
                ? `${Number(
                    interpretation.latency_seconds
                ).toFixed(4)}s`
                : "--";

        const tokens =
            interpretation.usage?.total_tokens
                ?? "Not reported";

        provider.textContent =
            `Provider: ${interpretation.provider || "--"} | ` +
            `Latency: ${latency} | ` +
            `Tokens: ${tokens} | ` +
            `Fallback: ${interpretation.fallback ?? "--"}`;


        // PROMPT VERSION

        const prompt = document.createElement("p");

        prompt.className = "muted";

        prompt.textContent =
            `Prompt version: ${
                interpretation.prompt_version || "--"
            }`;


        // HUMAN APPROVAL REQUIREMENT

        const approval =
            document.createElement("p");

        approval.className = "warning";

        approval.textContent =
            "AI interpretation only — no automatic execution.";


        // ASSEMBLE MESSAGE CARD

        card.append(
            summary,
            classification
        );

        if (event.station) {
            card.appendChild(station);
        }

        if (event.material) {
            card.appendChild(material);
        }

        if (event.duration_days != null) {
            card.appendChild(duration);
        }

        card.append(
            confidence,
            provider,
            prompt,
            approval
        );


        // FALLBACK WARNING

        if (interpretation.fallback) {
            const fallback =
                document.createElement("p");

            fallback.className = "warning";

            fallback.textContent =
                "Fallback parser used. " +
                "Human verification is recommended.";

            card.appendChild(fallback);
        }


        // MISSING INFORMATION AND CLARIFICATION

        if (event.requires_clarification) {
            const clarification =
                document.createElement("p");

            clarification.className = "warning";

            clarification.textContent =
                `Clarification required: ` +
                `${
                    event.clarification_question ||
                    "Additional information is required."
                }`;

            card.appendChild(clarification);

            if (event.missing_fields?.length) {
                const missing =
                    document.createElement("p");

                missing.className = "warning";

                missing.textContent =
                    `Missing information: ` +
                    event.missing_fields.join(", ");

                card.appendChild(missing);
            }
        }


        // COMPLETE STRUCTURED EVENT

        const details = document.createElement("pre");

        details.textContent =
            JSON.stringify(event, null, 2);

        card.appendChild(details);

        container.appendChild(card);
    }
}


// ==========================================
// DECISION EXPLANATION ITEMS
// ==========================================

function renderExplanationItems(id, items) {
    const container = $(id);

    if (!container) {
        return;
    }

    container.replaceChildren();

    if (!Array.isArray(items) || !items.length) {
        container.textContent = "None identified.";

        return;
    }

    for (const item of items) {
        const div = document.createElement("div");

        div.className = "explanation-item";

        div.textContent = item;

        container.appendChild(div);
    }
}


// ==========================================
// CLEAR UNAVAILABLE DECISION EXPLANATIONS
// ==========================================

function clearDecisionExplanation(message) {
    setText(
        "explanation-status",
        message
    );

    for (const id of [
        "decision-explanations",
        "decision-risks",
        "decision-recommendations"
    ]) {
        setText(
            id,
            "No current explanation available."
        );
    }
}


// ==========================================
// PRODUCTION DECISION EXPLANATION
// ==========================================

function renderDecisionExplanation(data) {
    const draft = currentApprovalDraft;

    if (
        !draft ||
        data.draft_id !== draft.id ||
        data.day !== draft.day ||
        data.draft_status !== draft.status
    ) {
        clearDecisionExplanation(
            "Waiting for explanation matching the current draft..."
        );

        return;
    }

    setText(
        "explanation-status",
        `Draft #${data.draft_id} | ` +
        `Day ${data.day} | ` +
        `Method: ${data.method} | ` +
        `Status: ${data.draft_status}`
    );

    renderExplanationItems(
        "decision-explanations",
        data.explanations
    );

    renderExplanationItems(
        "decision-risks",
        data.risks
    );

    renderExplanationItems(
        "decision-recommendations",
        data.recommendations
    );
}


// ==========================================
// AUTOMATIC AI DASHBOARD REFRESH
// ==========================================

async function refreshAIPanels() {
    if (aiPanelsRefreshing) {
        return;
    }

    aiPanelsRefreshing = true;

    try {
        const [
            status,
            records,
            explanation
        ] = await Promise.allSettled([
            api("/api/ai/inbox/status"),
            api("/api/ai/inbox"),
            api("/api/replan/explanation")
        ]);


        // AI WORKER STATUS

        if (status.status === "fulfilled") {
            const data = status.value;

            setText(
                "ai-inbox-status",
                `Worker: ${
                    data.running
                        ? "Running"
                        : "Stopped"
                } | ` +
                `Processed: ${data.processed_messages} | ` +
                `Processing: ${data.processing_messages} | ` +
                `Stored: ${data.stored_records} | ` +
                `Error: ${data.last_error || "None"}`
            );

            const statusElement = $("ai-inbox-status");

            if (statusElement) {
                statusElement.className =
                    data.running && !data.last_error
                        ? "up"
                        : "warning";
            }

        } else {
            setText(
                "ai-inbox-status",
                status.reason.message
            );

            const statusElement = $("ai-inbox-status");

            if (statusElement) {
                statusElement.className = "danger";
            }
        }


        // AUTOMATIC AI INBOX RECORDS

        if (records.status === "fulfilled") {
            renderAIInbox(
                records.value
            );

        } else {
            setText(
                "ai-inbox-records",
                records.reason.message
            );
        }


        // PRODUCTION DECISION EXPLANATIONS

        if (
            decisionInProgress ||
            replanInProgress
        ) {
            clearDecisionExplanation(
                "Waiting for the production decision to finish..."
            );

        } else if (
            explanation.status === "fulfilled"
        ) {
            renderDecisionExplanation(
                explanation.value
            );

        } else {
            clearDecisionExplanation(
                explanation.reason.message
            );
        }

    } catch (error) {
        setText(
            "ai-inbox-status",
            error.message
        );

        clearDecisionExplanation(
            "Unable to retrieve decision explanation."
        );

    } finally {
        aiPanelsRefreshing = false;
    }
}


// ==========================================
// MANUAL PRODUCTION REPLANNING
// ==========================================

$("replan-button").addEventListener(
    "click",
    async () => {
        if (
            decisionInProgress ||
            replanInProgress
        ) {
            return;
        }

        replanInProgress = true;

        currentApprovalDraft = null;

        updateApprovalControls();

        clearDecisionExplanation(
            "Generating revised production plan..."
        );

        setText(
            "draft-status",
            "Generating revised production plan..."
        );

        try {
            const draft = await api(
                "/api/replan",
                {
                    method: "POST"
                }
            );

            if (draft.status === "skipped") {
                clearDraft(draft.reason);

            } else {
                renderDraft(draft);
            }

        } catch (error) {
            setText(
                "error",
                error.message
            );

            currentApprovalDraft = null;

        } finally {
            replanInProgress = false;

            updateApprovalControls();

            await refreshDashboard();

            await Promise.allSettled([
                refreshDetails(),
                refreshAIPanels()
            ]);
        }
    }
);


// ==========================================
// PERSISTENT AUDIT HISTORY
// ==========================================

async function loadAuditHistory(
    suppliedKey = null
) {
    const key = suppliedKey ||
        $("approval-key").value.trim();

    if (!key) {
        setText(
            "audit-history",
            "Enter your approval key first."
        );

        return;
    }

    try {
        const result = await api(
            "/api/audit",
            {
                headers: {
                    "X-Approval-Key": key
                }
            }
        );

        if (!result.length) {
            setText(
                "audit-history",
                "No audit records yet."
            );

            return;
        }

        renderLogs(
            "audit-history",
            result.slice().reverse().map(entry =>
                `${entry.timestamp} | ` +
                `${entry.action} | ` +
                JSON.stringify(entry.details)
            )
        );

    } catch (error) {
        setText(
            "audit-history",
            error.message
        );
    }
}


// ==========================================
// HUMAN APPROVAL AND REJECTION
// ==========================================

async function submitDecision(decision) {
    if (
        decisionInProgress ||
        replanInProgress
    ) {
        return;
    }

    const draft = currentApprovalDraft;

    const key =
        $("approval-key").value.trim();

    const reason =
        $("decision-reason").value.trim();

    if (
        !draft ||
        draft.status !== "draft" ||
        !draft.state_fingerprint ||
        draft.committed
    ) {
        setText(
            "approval-result",
            "No valid production draft available."
        );

        return;
    }

    if (
        decision === "approve" &&
        draft.warnings?.length
    ) {
        setText(
            "approval-result",
            "Resolve validation warnings before approval."
        );

        return;
    }

    if (!key) {
        setText(
            "approval-result",
            "Enter your approval key."
        );

        return;
    }

    if (!reason) {
        setText(
            "approval-result",
            "Enter a decision reason."
        );

        return;
    }

    const confirmed = window.confirm(
        decision === "approve"
            ? `Approve Draft #${draft.id} for Day ${draft.day}? ` +
              "This will submit the production plan to the factory."
            : `Reject Draft #${draft.id}?`
    );

    if (!confirmed) {
        return;
    }

    decisionInProgress = true;

    updateApprovalControls();

    clearDecisionExplanation(
        "Processing human decision..."
    );

    setText(
        "approval-result",
        "Processing human decision..."
    );

    try {
        const result = await api(
            "/api/plan/decision",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json",
                    "X-Approval-Key": key
                },

                body: JSON.stringify({
                    draft_id: draft.id,
                    decision: decision,
                    state_fingerprint:
                        draft.state_fingerprint,
                    reason: reason
                })
            }
        );

        setText(
            "approval-result",
            JSON.stringify(result, null, 2)
        );

        currentApprovalDraft = null;

        $("decision-reason").value = "";

        if (result.status === "committed") {
            setText(
                "draft-status",
                `Draft #${draft.id} successfully committed.`
            );

        } else if (
            result.status === "rejected"
        ) {
            setText(
                "draft-status",
                `Draft #${draft.id} rejected by human reviewer.`
            );
        }

        await loadAuditHistory(key);

    } catch (error) {
        currentApprovalDraft = null;

        setText(
            "approval-result",
            error.message +
            "\nCheck factory state before retrying " +
            "if submission outcome is uncertain."
        );

    } finally {
        decisionInProgress = false;

        $("approval-key").value = "";

        updateApprovalControls();

        await refreshDashboard();

        await Promise.allSettled([
            refreshDetails(),
            refreshAIPanels()
        ]);
    }
}


// ==========================================
// APPROVAL BUTTON EVENT LISTENERS
// ==========================================

$("approve-button").addEventListener(
    "click",
    () => submitDecision("approve")
);


$("reject-button").addEventListener(
    "click",
    () => submitDecision("reject")
);


$("audit-button").addEventListener(
    "click",
    async () => {
        if (decisionInProgress) {
            return;
        }

        const button = $("audit-button");

        button.disabled = true;

        try {
            await loadAuditHistory();

        } finally {
            $("approval-key").value = "";

            updateApprovalControls();
        }
    }
);


// ==========================================
// DASHBOARD INITIALISATION
// ==========================================

async function initialiseDashboard() {
    updateApprovalControls();

    await refreshDashboard();

    await Promise.allSettled([
        refreshDetails(),
        refreshAIPanels()
    ]);
}

initialiseDashboard();


// ==========================================
// AUTOMATIC REFRESH INTERVALS
// ==========================================

// Factory status and production drafts:
// refresh every 3 seconds.

setInterval(
    refreshDashboard,
    3000
);


// Automatic AI inbox and explanations:
// refresh every 5 seconds.

setInterval(
    refreshAIPanels,
    5000
);


// Materials, forecasting and history:
// refresh every 15 seconds.

setInterval(
    refreshDetails,
    15000
);

// ==========================================
// FUTURE MACHINE CAPACITY PROJECTIONS
// ==========================================

let capacityRefreshing = false;

function capacityClass(status) {
    const classes = {
        UP: "capacity-up",
        ASSUMED_UP: "capacity-up",
        DOWN: "capacity-down",
        ESTIMATED_DOWN: "capacity-down",
        ESTIMATED_UP: "capacity-recovery",
        DEGRADED: "capacity-degraded",
        UNKNOWN: "capacity-unknown"
    };

    return classes[status] || "capacity-unknown";
}


// ==========================================
// CAPACITY DASHBOARD RENDERING
// ==========================================

function renderCapacity(data) {

    const stations = data.stations || [];

    const days = Array.from(
        { length: data.horizon_days },
        (_, i) => data.current_day + i
    );

    let normalCapacity = 0;
    let currentCapacity = 0;
    let potentialOvertime = 0;
    let overtimeCost = 0;
    let unknownCapacity = false;
    let unknownOvertime = false;

    for (const station of stations) {

        normalCapacity +=
            station.normal_capacity_minutes || 0;

        const today = station.daily_capacity.find(
            d => d.day === data.current_day
        );

        if (
            !today ||
            today.regular_capacity_minutes == null
        ) {
            unknownCapacity = true;
        } else {
            currentCapacity +=
                today.regular_capacity_minutes;
        }

        if (
            !today ||
            today.potential_overtime_minutes == null ||
            today.maximum_overtime_cost_rm == null
        ) {
            unknownOvertime = true;
        } else {
            potentialOvertime +=
                today.potential_overtime_minutes;

            overtimeCost +=
                today.maximum_overtime_cost_rm;
        }
    }

    const capacityLoss =
        normalCapacity > 0
            ? normalCapacity - currentCapacity
            : 0;

    const lossPercentage =
        normalCapacity > 0
            ? capacityLoss / normalCapacity * 100
            : 0;


    // ======================================
    // SUMMARY METRICS
    // ======================================

    setText(
        "normal-capacity",
        number(normalCapacity) + " min"
    );

    setText(
        "current-capacity",
        unknownCapacity
            ? "Unknown"
            : number(currentCapacity) + " min"
    );

    setText(
        "capacity-loss",
        unknownCapacity
            ? "Unknown"
            : number(capacityLoss) + " min (" +
                lossPercentage.toFixed(1) + "%)"
    );

    setText(
        "potential-overtime",
        unknownOvertime
            ? "Unknown"
            : number(potentialOvertime) + " min"
    );

    setText(
        "overtime-cost",
        unknownOvertime
            ? "Unknown"
            : money(overtimeCost)
    );

    setText(
        "capacity-status",
        `Day ${data.current_day} | ` +
        `Horizon: ${data.horizon_days} days | ` +
        `Stations: ${stations.length} | ` +
        "Advisory projection"
    );

    $("capacity-status").className = "muted";


    // ======================================
    // MACHINE RECOVERY ESTIMATES
    // ======================================

    renderTable(
        "recovery-body",
        stations.map(station => [

            station.station,

            station.name,

            station.current_status,

            number(
                station.normal_capacity_minutes
            ) + " min",

            station.current_status === "UP"
                ? "Operational"
                : station.estimated_return_day != null
                    ? "Day " + station.estimated_return_day
                    : "Unknown",

            station.recovery_message_id || "--"
        ])
    );


    // ======================================
    // CAPACITY TABLE HEADERS
    // ======================================

    const head = $("capacity-head");

    head.replaceChildren();

    const headerRow =
        document.createElement("tr");

    for (const label of [
        "Station",
        ...days.map(day => `Day ${day}`)
    ]) {

        const th =
            document.createElement("th");

        th.textContent = label;

        headerRow.appendChild(th);
    }

    head.appendChild(headerRow);


    // ======================================
    // COLOUR-CODED CAPACITY TABLE
    // ======================================

    const body = $("capacity-body");

    body.replaceChildren();

    for (const station of stations) {

        const tr =
            document.createElement("tr");

        const name =
            document.createElement("td");

        name.textContent = station.station;

        tr.appendChild(name);

        for (const day of days) {

            const projection =
                station.daily_capacity.find(
                    item => item.day === day
                );

            const td =
                document.createElement("td");

            const status =
                projection?.status || "UNKNOWN";

            const capacity =
                projection?.regular_capacity_minutes;

            td.className = capacityClass(status);

            td.textContent =
                capacity == null
                    ? "?"
                    : number(capacity);

            td.title =
                `Station: ${station.station} | ` +
                `Day: ${day} | ` +
                `Status: ${status} | ` +
                (
                    capacity == null
                        ? "Capacity unknown"
                        : `${capacity} minutes`
                ) +
                (
                    projection?.estimated
                        ? " | Estimated"
                        : ""
                );

            tr.appendChild(td);
        }

        body.appendChild(tr);
    }


    // ======================================
    // POTENTIAL OVERTIME BY STATION
    // ======================================

    renderTable(
        "overtime-body",
        stations.map(station => {

            const today =
                station.daily_capacity.find(
                    d => d.day === data.current_day
                );

            return [

                station.station,

                today?.regular_capacity_minutes == null
                    ? "Unknown"
                    : number(
                        today.regular_capacity_minutes
                    ) + " min",

                today?.potential_overtime_minutes == null
                    ? "Unknown"
                    : number(
                        today.potential_overtime_minutes
                    ) + " min",

                today?.maximum_overtime_cost_rm == null
                    ? "Unknown"
                    : money(
                        today.maximum_overtime_cost_rm
                    )
            ];
        })
    );


    // ======================================
    // PROJECTION ASSUMPTIONS
    // ======================================

    const assumptions =
        $("capacity-assumptions");

    assumptions.replaceChildren();

    for (const assumption of data.assumptions || []) {

        const item =
            document.createElement("div");

        item.className = "log-entry";

        item.textContent = assumption;

        assumptions.appendChild(item);
    }
}


// ==========================================
// CLEAR STALE CAPACITY INFORMATION
// ==========================================

function clearCapacity(message) {

    setText("capacity-status", message);

    $("capacity-status").className = "danger";

    for (const id of [
        "normal-capacity",
        "current-capacity",
        "capacity-loss",
        "potential-overtime",
        "overtime-cost"
    ]) {
        setText(id, "--");
    }

    $("recovery-body").replaceChildren();
    $("capacity-head").replaceChildren();
    $("capacity-body").replaceChildren();
    $("overtime-body").replaceChildren();

    setText(
        "capacity-assumptions",
        "Projection unavailable."
    );
}


// ==========================================
// AUTOMATIC CAPACITY REFRESH
// ==========================================

async function refreshCapacity() {

    if (capacityRefreshing) {
        return;
    }

    if (!$("capacity-status")) {
        return;
    }

    capacityRefreshing = true;

    try {

        const data = await api("/api/capacity");

        renderCapacity(data);

    } catch (error) {

        console.error(
            "Capacity dashboard error:",
            error
        );

        clearCapacity(
            "Capacity projection unavailable: " +
            error.message
        );

    } finally {

        capacityRefreshing = false;
    }
}


// ==========================================
// CAPACITY DASHBOARD INITIALISATION
// ==========================================

refreshCapacity();

setInterval(
    refreshCapacity,
    5000
);

console.log("Kenari capacity module loaded.");
