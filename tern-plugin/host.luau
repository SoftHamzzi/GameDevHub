--!strict
-- The hubs pane's data and clicks: what each hub is doing and the reviews waiting; a click opens the
-- page the way Tern opens web links. It reads what the window half polled; it asks the hubs nothing.

local hubs = require("./hubs")

local WATCH_MS = 2000
local SUMMARY_CHARS = 90

type State = { active: boolean, seen: string }

local function firstLine(summary: string): string
	local line = string.match((string.gsub(summary, "%[%[image:[^%]]*%]%]", "")), "[^\r\n]*") :: string
	local cut = utf8.offset(line, SUMMARY_CHARS + 1)
	return if cut and cut <= #line then string.sub(line, 1, cut - 1) .. "…" else line
end

local function encoded(id: string): string
	return (string.gsub(id, "[^%w%-_%.~/]", function(byte: string)
		return string.format("%%%02X", string.byte(byte))
	end))
end

local function model()
	local status: any = tern.kv.get("status") or {}
	local list = {}
	for _, hub in hubs.HUBS do
		local known: hubs.Status? = status[hub.id]
		local count = known and known.reviews or 0
		local reviews = {}
		for _, review in (known and known.waiting) or {} do
			table.insert(reviews, {
				id = encoded(review.id),
				name = review.name,
				summary = firstLine(review.summary),
				answered = review.answered,
			})
		end
		table.insert(list, {
			id = hub.id,
			icon = hub.icon,
			name = hubs.name(hub),
			down = known ~= nil and known.down,
			note = if not known
				then tern.i18n.t("panel.checking")
				elseif known.down then tern.i18n.t("panel.down")
				elseif count > 0 then tern.i18n.t("panel.reviews", { count = count })
				else tern.i18n.t("panel.running"),
			reviews = reviews,
		})
	end
	return { hubs = list, open = tern.i18n.t("panel.open"), answered = tern.i18n.t("panel.answered") }
end

-- The window half rewrites "status" only when something changed; look for that while the pane lives.
local function watch(state: State, cx: BlockCx)
	tern.timer(WATCH_MS, function()
		if not state.active then
			return
		end
		local seen = tern.json.encode({ tern.kv.get("status"), tern.kv.get("url.asset"), tern.kv.get("url.game") })
		if seen ~= state.seen then
			state.seen = seen
			cx:render()
		end
		watch(state, cx)
	end)
end

local panel: BlockDef<State> = {
	init = function(cx)
		local state: State = { active = true, seen = "" }
		watch(state, cx)
		return state
	end,
	title = function()
		return tern.i18n.t("group")
	end,
	model = model,
	unmount = function(state)
		state.active = false
	end,
	event = function(_, ev: any, cx)
		if ev.ev ~= "click" then
			return
		end
		local kind, id = string.match(ev.key, "^(%a+):(.+)$")
		for _, hub in hubs.HUBS do
			if kind == "open" and id == hub.id then
				cx:open(hubs.address(hub))
			end
		end
		if kind == "review" then
			cx:open(hubs.address(hubs.HUBS[1]) .. "#inbox=" .. id)
		end
	end,
}

tern.block.define("panel", panel)
