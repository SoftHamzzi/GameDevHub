--!strict
local ui = tern.ui
local ternExe = if tern.runtime.os == "windows" then "tern.com" else "tern"
local labels = { "에이전트", "설계·진행", "코드 맵", "작업 보드" }
local pageSize = 12

type Entry = { label: string, detail: string, path: string?, folder: boolean? }
type State = {
    active: boolean,
    root: string,
    scripts: string?,
    tab: number,
    view: number,
    page: number,
    selected: number,
    data: any?,
    busy: boolean,
    browser: boolean,
    message: string?,
}

local function projectPaths(cwd: string?): (string, string?)
    local candidate = string.gsub(cwd or "", "\\", "/"):gsub("/+$", "")
    while candidate ~= "" do
        local marker = candidate .. "/.hub/project-map-dir"
        if tern.fs.exists(marker) then
            local ok, contents = pcall(tern.fs.read, marker, 1024)
            if ok then
                local relative = contents:match("^([^\r\n]+)")
                if relative and not relative:find("^/") and not relative:find("%.%.")
                    and not relative:find("[:\\]") then
                    local scripts = candidate .. "/" .. relative .. "/"
                    if tern.fs.exists(scripts .. "snapshot.py") then
                        return candidate, scripts
                    end
                end
            end
        end
        candidate = candidate:match("^(.*)/[^/]+$") or ""
    end
    return cwd or "", nil
end

local function refresh(state: State, cx: BlockCx)
    local scripts = state.scripts
    if not scripts then
        state.message = "Run GameDevHub setup in this project before opening ProjectMap."
        return
    end
    if state.busy then
        return
    end
    state.busy = true
    state.message = nil
    local started = pcall(function()
        tern.process.run({ "python", scripts .. "snapshot.py", "--project", state.root, "--json" },
            { cwd = state.root, timeout_ms = 12000 }, function(result)
                if not state.active then
                    return
                end
                state.busy = false
                if result.status ~= 0 then
                    state.message = if result.timed_out then "자료 읽기가 너무 오래 걸렸습니다." else "저장소 자료를 읽지 못했습니다. Python과 저장소 경로를 확인해 주세요."
                else
                    local ok, resultData = pcall(tern.json.decode, result.stdout)
                    if ok and type(resultData) == "table" and resultData.schema == 1 then
                        state.data = resultData
                    else
                        state.message = "지도 자료의 형식이 맞지 않습니다."
                    end
                end
                cx:render()
            end)
    end)
    if not started then
        state.busy = false
        state.message = "Python을 실행하지 못했습니다. 터미널에서 python 명령을 쓸 수 있는지 확인해 주세요."
    end
end

local function browser(state: State, cx: BlockCx, external: boolean)
    local scripts = state.scripts
    if not scripts or state.browser then
        return
    end
    state.browser = true
    local argv = { "python", scripts .. "server.py", "--project", state.root }
    if external then
        table.insert(argv, "--browser")
    else
        table.insert(argv, "--tern-pane")
        table.insert(argv, tostring(cx.pane))
    end
    local started = pcall(function()
        tern.process.run(argv, { cwd = state.root, timeout_ms = 24000 }, function(result)
            if not state.active then
                return
            end
            state.browser = false
            if result.status ~= 0 then
                if external then
                    cx:toast("error", "기본 브라우저에서 지도를 열지 못했습니다.", "지도 서버가 실행 중인지 확인해 주세요.")
                else
                    cx:toast("error", "Tern 브라우저에서 지도를 열지 못했습니다.", "기본 브라우저에서 열려면 o 키를 누르세요.")
                end
            end
            cx:render()
        end)
    end)
    if not started then
        state.browser = false
        cx:toast("error", "Python을 실행하지 못했습니다.")
    end
end

local function openAssetHub(state: State, cx: BlockCx)
    local scripts = state.scripts
    if not scripts or state.browser then
        return
    end
    state.browser = true
    local argv = { "python", scripts .. "server.py", "--project", state.root, "--tern-asset-hub", tostring(cx.pane) }
    local started = pcall(function()
        tern.process.run(argv, { cwd = state.root, timeout_ms = 24000 }, function(result)
            if not state.active then
                return
            end
            state.browser = false
            if result.status ~= 0 then
                cx:toast("error", "에셋 매니저를 열지 못했습니다.", "http://127.0.0.1:8765 또는 AssetHub 서버를 확인해 주세요.")
            end
            cx:render()
        end)
    end)
    if not started then
        state.browser = false
        cx:toast("error", "Python을 실행하지 못했습니다.")
    end
end

local function planPercent(passed: number, total: number): string
    return if total > 0 then string.format("%d%%", math.floor(passed * 100 / total + 0.5)) else "기록 없음"
end

local function rowsOf(state: State): { Entry }
    local rows: { Entry } = {}
    local data = state.data
    if not data then
        return rows
    end
    if state.tab == 1 then
        for _, agent in data.agents.nodes do
            local name = if agent.id == "lead" then "Lead · 총괄" else agent.id
            local model = agent.resolved_model or "설정에서 확인할 수 없음"
            local tools = if agent.tools_count then " · 도구 " .. tostring(agent.tools_count) .. "개" else ""
            table.insert(rows, { label = name, detail = model .. tools, path = agent.path })
        end
    elseif state.tab == 2 then
        if state.view == 1 then
            for _, doc in data.design_plan.plans do
                table.insert(rows, { label = doc.title, path = doc.path, detail = string.format("%s · %s · 통과 %d/%d행",
                    doc.category, planPercent(doc.checks.pass, doc.total), doc.checks.pass, doc.total) })
            end
        elseif state.view == 2 then
            for _, doc in data.design_plan.design do
                table.insert(rows, { label = doc.title, path = doc.path,
                    detail = string.format("%s · 열린 질문 %d개", doc.category, doc.open_questions) })
            end
        else
            for _, item in data.design_plan.milestones do
                table.insert(rows, { label = item.id .. " · " .. item.title,
                    detail = planPercent(item.progress.passed, item.progress.total), path = data.design_plan.roadmap_path })
            end
        end
    elseif state.tab == 3 then
        for _, module in data.code_arch.modules do
            if module.id ~= "Tests" or state.view == 2 then
                table.insert(rows, { label = if module.id == "root" then "최상위 폴더" else module.id, path = module.path,
                    folder = true, detail = string.format("헤더 %d개 · 소스 %d개 · %d줄", module.headers, module.cpp, module.loc) })
            end
        end
    elseif state.view == 1 then
        local review = { PASS = "통과", FAIL = "실패", none = "없음" }
        for _, unit in data.live_units.units do
            local title = if type(unit.title_ko) == "string" and unit.title_ko ~= "" then (unit.id .. " · " .. unit.title_ko) else unit.id
            local stage = if type(unit.stage_ko) == "string" and unit.stage_ko ~= "" then unit.stage_ko else (if unit.state == "landed" then "합침·빌드 대기" else "열림")
            table.insert(rows, { label = title, path = unit.plan_path, detail = string.format("%s · 검토 %s · 검사 %d건 · 파일 %d개",
                stage, review[unit.review.verdict] or "없음", #unit.checks, #unit.owned + #unit.claims) })
        end
    else
        local key = ({ "", "questions", "human", "in_progress" })[state.view]
        for _, item in data.design_plan.status[key].items do
            table.insert(rows, { label = item.title, detail = table.concat(item.detail, " "),
                path = item.links[1] or data.design_plan.status_path })
        end
    end
    return rows
end

local function selectTab(state: State, tab: number)
    state.tab = tab
    state.view = 1
    state.page = 1
    state.selected = 1
end

local function selectView(state: State, view: number)
    state.view = view
    state.page = 1
    state.selected = 1
end

local function movePage(state: State, rows: { Entry }, delta: number)
    state.page = math.clamp(state.page + delta, 1, math.max(1, math.ceil(#rows / pageSize)))
    state.selected = (state.page - 1) * pageSize + 1
end

local function openRow(state: State, cx: BlockCx, row: Entry?)
    if not row or not row.path then
        return
    end
    local path = state.root .. "/" .. row.path
    if not row.folder then
        cx:open(path)
        return
    end
    -- Open a native Tern tab rooted in the selected module, not Windows Explorer.
    local started = pcall(function()
        tern.process.run({ ternExe, "new", "tab", "--cwd", path },
            { cwd = state.root, env = { TERN_PANE = tostring(cx.pane) }, timeout_ms = 5000 }, function(result)
                if state.active and result.status ~= 0 then
                    cx:toast("error", "Tern에서 폴더를 열지 못했습니다.")
                end
            end)
    end)
    if not started then
        cx:toast("error", "Tern 명령을 실행하지 못했습니다.")
    end
end

local function button(label: string, action: string, pressed: boolean?, keys: { string }?): Node
    return ui.button(label, { actions = { click = action }, on = pressed, keys = keys })
end

local function dashboard(state: State): BlockView
    local stamp = if state.busy then "저장소 읽는 중" else "저장소에서 직접 읽음"
    local data = state.data
    if data and not state.busy then
        stamp = "읽은 시간 " .. string.sub(data.generated_at, 12, 19)
    end
    local tabs: { Node } = {}
    for tab, label in labels do
        table.insert(tabs, button(label, "tab=" .. tostring(tab), tab == state.tab, { tostring(tab) }))
    end
    local main = { ui.row(tabs), ui.row({
        button("새로고침", "refresh", nil, { "r" }),
        ui.button("상세 그래프 열기", { actions = { click = "browser" }, keys = { "b" }, busy = state.browser, variant = "primary" }),
        ui.button("기본 브라우저에서 열기", { actions = { click = "browser-external" }, keys = { "o" }, disabled = state.browser }),
        ui.button("에셋 매니저", { actions = { click = "asset-hub" }, keys = { "a" }, disabled = state.browser }),
        ui.text({ ui.span(stamp, "dim") }),
    }) }
    if state.message then
        table.insert(main, ui.text({ ui.span(state.message, "warn") }))
    end
    if not data then
        return { main = ui.col(main) }
    end
    local d = data.design_plan
    local total = 0
    for _, count in d.checks do
        total += count
    end
    table.insert(main, ui.stats({
        { label = "에이전트", value = tostring(#data.agents.nodes) },
        { label = "기획 확정", value = tostring(d.confirmed) },
        { label = "계획 통과율", value = planPercent(d.checks.pass, total) },
        { label = "C++ 모듈", value = tostring(#data.code_arch.modules) },
        { label = "열린 단위", value = tostring(data.live_units.open_count) },
    }))
    if state.tab == 1 then
        local pipeline = {}
        for _, phase in data.agents.pipeline do
            table.insert(pipeline, phase.title)
        end
        table.insert(main, ui.text(table.concat(pipeline, "  →  ")))
    elseif state.tab == 2 then
        table.insert(main, ui.row({ button("계획", "view=1", state.view == 1), button("기획", "view=2", state.view == 2),
            button("출시 목표", "view=3", state.view == 3) }))
    elseif state.tab == 3 then
        local source = if data.code_arch.fan_in_source == "compiler" then "컴파일 기록 기준" else "#include에서 추정"
        table.insert(main, ui.row({ button("Tests 제외", "view=1", state.view == 1), button("Tests 포함", "view=2", state.view == 2),
            ui.text(source) }))
    else
        local window = data.live_units.build_window
        local stampBuild = if window == "open" then "빌드 창 열림" elseif window == "closed" then "빌드 창 닫힘" else "빌드 창 미확인"
        table.insert(main, ui.row({ button("작업 단위", "view=1", state.view == 1),
            button("질문 " .. tostring(d.status.questions.count), "view=2", state.view == 2),
            button("사람 확인 " .. tostring(d.status.human.count), "view=3", state.view == 3),
            button("다음 작업 " .. tostring(d.status.in_progress.count), "view=4", state.view == 4), ui.text(stampBuild) }))
    end
    local rows = rowsOf(state)
    local pages = math.max(1, math.ceil(#rows / pageSize))
    local page = math.min(state.page, pages)
    local low = (page - 1) * pageSize + 1
    local visible: { TableRow } = {}
    for index = low, math.min(low + pageSize - 1, #rows) do
        local row = rows[index]
        local action: Cell = if row.path then { button = { text = if row.folder then "폴더 열기" else "파일 열기", act = "open-row", variant = "quiet" } } else ""
        local detail: Cell = row.detail
        if row.path then
            local where = if row.folder then ui.span(row.path, "mono") else ui.path(row.path, state.root)
            detail = { where, ui.span(" · " .. row.detail, "dim") }
        end
        table.insert(visible, { id = tostring(index), title = row.label, cells = { row.label, detail, action } })
    end
    table.insert(main, ui.table({ { id = "label", head = "이름", grow = 1 },
        { id = "detail", head = "경로와 상태", grow = 2, priority = 1 }, { id = "action", head = "열기", priority = 2 } }, visible,
        { selectable = true, selected = tostring(state.selected), empty = "표시할 기록이 없습니다." }))
    return { main = ui.col(main), dock = ui.col({ ui.row({
        ui.button("이전 쪽", { actions = { click = "previous" }, disabled = page <= 1 }),
        ui.text(string.format("%d / %d쪽 · %d개", page, pages, #rows)),
        ui.button("다음 쪽", { actions = { click = "next" }, disabled = page >= pages }),
        ui.text({ ui.span("↑↓ 선택 · Enter 열기 · ←→ 쪽 이동", "dim") }),
    }) }) }
end

local director: BlockDef<State> = {
    font = "sans",
    init = function(cx, _args, saved)
        local root, scripts = projectPaths(cx.cwd)
        local state: State = { active = true, root = root, scripts = scripts, tab = 1, view = 1, page = 1, selected = 1,
            busy = false, browser = false }
        if type(saved) == "table" and type(saved.tab) == "number" and labels[saved.tab] then
            state.tab = saved.tab
        end
        refresh(state, cx)
        return state
    end,
    save = function(state)
        return { tab = state.tab }
    end,
    view = dashboard,
    unmount = function(state)
        state.active = false
    end,
    key = function(state, key, cx)
        if key.ctrl or key.alt or key.meta then
            return false
        end
        local name = key.name
        local tab = tonumber(name)
        if tab and labels[tab] then
            selectTab(state, tab)
        elseif name == "r" then
            refresh(state, cx)
        elseif name == "b" or name == "o" then
            browser(state, cx, name == "o")
        elseif name == "a" then
            openAssetHub(state, cx)
        elseif name == "left" or name == "right" or name == "up" or name == "down" or name == "enter" then
            local rows = rowsOf(state)
            if name == "left" or name == "right" then
                movePage(state, rows, if name == "left" then -1 else 1)
            elseif name == "enter" then
                openRow(state, cx, rows[state.selected])
            else
                state.selected = math.clamp(state.selected + (if name == "up" then -1 else 1), 1, math.max(1, #rows))
                state.page = math.ceil(state.selected / pageSize)
            end
        else
            return false
        end
        return true
    end,
    event = function(state, ev, cx)
        local action = ev.act
        if action == "refresh" then
            refresh(state, cx)
        elseif action == "browser" or action == "browser-external" then
            browser(state, cx, action == "browser-external")
        elseif action == "asset-hub" then
            openAssetHub(state, cx)
        elseif action == "previous" or action == "next" then
            movePage(state, rowsOf(state), if action == "previous" then -1 else 1)
        elseif action == "tab" and tonumber(ev.value) and labels[tonumber(ev.value) :: number] then
            selectTab(state, tonumber(ev.value) :: number)
        elseif action == "view" and tonumber(ev.value) then
            selectView(state, tonumber(ev.value) :: number)
        elseif ev.ev == "select" or ev.ev == "activate" or action == "open-row" then
            local index = tonumber(ev.item)
            if index then
                state.selected = index
                if ev.ev == "activate" or action == "open-row" then
                    openRow(state, cx, rowsOf(state)[index])
                end
            end
        end
    end,
}
tern.block.define("director", director)
