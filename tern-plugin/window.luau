--!strict
-- Sidebar buttons, the pane toggle and the only polling. Pages open the way Tern opens web links
-- (Settings › General › Links › Open web links in), never in a pane of their own.

local hubs = require("./hubs")
type Hub = hubs.Hub
type Status = hubs.Status

local REFRESH_MS = 15000
local TIMEOUT_MS = 10000
local PANEL = "hubs.panel"
local PANEL_CHORD = "ctrl+alt+h"
local CHORDS: { [string]: string } = { asset = "ctrl+alt+a", game = "ctrl+alt+p" }

local status: { [string]: Status } = {}
local stored = ""

local function chordLabel(chord: string): string
	return (string.gsub(chord, "%a+", function(word: string)
		return string.upper(string.sub(word, 1, 1)) .. string.sub(word, 2)
	end))
end

local function model()
	local buttons = {}
	for _, hub in hubs.HUBS do
		local known = status[hub.id]
		local n = known and known.reviews or 0
		local down = known ~= nil and known.down
		local args = { name = hubs.name(hub), url = hubs.address(hub), count = n, keys = chordLabel(CHORDS[hub.id]) }
		table.insert(buttons, {
			id = hub.id,
			icon = hub.icon,
			name = args.name,
			counted = hub.id == "asset",
			count = if n > 99 then "99+" elseif n > 0 then tostring(n) else "",
			down = down,
			tip = tern.i18n.t(if down then "tip.down" elseif n > 0 then "tip.reviews" else "tip.open", args),
		})
	end
	return { hubs = buttons, panel = tern.i18n.t("tip.panel", { keys = chordLabel(PANEL_CHORD) }) }
end

-- Redraws the sidebar and hands the pane what changed.
local function publish()
	tern.ui.update("hubs", model())
	local text = tern.json.encode(status)
	if text ~= stored then
		stored = text
		tern.kv.set("status", status)
	end
end

local function reviewsOf(body: any): (number, { hubs.Review })
	local waiting: { hubs.Review } = {}
	for _, item in body.items or {} do
		table.insert(waiting, {
			id = item.asset_id,
			name = item.name,
			summary = item.request_summary or "",
			answered = item.inbox_state ~= "waiting",
		})
	end
	return body.badge_count or 0, waiting
end

-- Asks a hub whether it answers; the asset hub's answer also carries the waiting reviews.
local function check(hub: Hub, done: ((cx: tern.WindowCx) -> ())?)
	local asked = hubs.address(hub)
	local origin = string.match(asked, "^%a+://[^/?#]+") :: string
	tern.fetch(origin .. hub.health, { timeout_ms = TIMEOUT_MS }, function(result, cx)
		-- An answer for an address changed while it was on the way says nothing about the new one.
		if hubs.address(hub) == asked then
			local found: Status = { down = result.error ~= nil }
			if hub.id == "asset" and not result.error and result.status == 200 then
				local ok, body = pcall(tern.json.decode, result.body)
				if ok and type(body) == "table" then
					found.reviews, found.waiting = reviewsOf(body)
				end
			end
			status[hub.id] = found
			publish()
		end
		if done then
			done(cx :: tern.WindowCx)
		end
	end)
end

local function poll()
	local left = #hubs.HUBS
	for _, hub in hubs.HUBS do
		check(hub, function()
			left -= 1
			if left == 0 then
				tern.timer(REFRESH_MS, poll)
			end
		end)
	end
end

-- A hub last seen down is asked again first, so a press never lands on an error page.
local function visit(cx: tern.WindowCx, hub: Hub, fromPalette: boolean)
	local known = status[hub.id]
	if not (known and known.down) then
		cx:open(hubs.address(hub))
		return
	end
	check(hub, function(cx)
		if not status[hub.id].down then
			cx:open(hubs.address(hub))
		elseif fromPalette then
			cx:toast("info", tern.i18n.t("tip.down", { name = hubs.name(hub), url = hubs.address(hub) }))
		end
	end)
end

-- One hubs pane per window: in front it is parked, elsewhere it is brought up, otherwise made.
local function togglePanel(cx: tern.WindowCx)
	for _, pane in cx.session:panes() do
		if pane.block == PANEL then
			if pane.parked then
				cx.layout:unpark(pane.pane, { focus = true })
			elseif cx.session:focused() == pane.pane then
				cx.layout:park(pane.pane)
			else
				cx.layout:focus(pane.pane)
			end
			return
		end
	end
	cx:new_block(PANEL, nil, "beside")
end

local function askAddress(cx: tern.WindowCx, hub: Hub)
	cx:prompt({
		value = hubs.address(hub),
		placeholder = tern.i18n.t("address.placeholder", { name = hubs.name(hub), url = hub.default }),
		icon = hub.icon,
	}):next(function(text, _, cx)
		if not text then
			return
		end
		local url = string.match(text, "^%s*(.-)%s*$") :: string
		if url == "" then
			tern.kv.set("url." .. hub.id, nil)
		else
			if not string.find(url, "://", 1, true) then
				url = "http://" .. url
			end
			if not hubs.isAddress(url) then
				(cx :: tern.WindowCx):toast("warning", tern.i18n.t("address.invalid", { url = url }))
				return
			end
			tern.kv.set("url." .. hub.id, url)
		end
		status[hub.id] = nil :: any
		publish()
		check(hub)
	end)
end

local function registerCommands()
	local group = tern.i18n.t("group")
	tern.command({
		id = "panel",
		title = tern.i18n.t("command.panel"),
		group = group,
		icon = "kanban",
		keys = { PANEL_CHORD },
		run = togglePanel,
	})
	for _, hub in hubs.HUBS do
		tern.command({
			id = "open_" .. hub.id,
			title = tern.i18n.t("command.open", { name = hubs.name(hub) }),
			group = group,
			icon = hub.icon,
			keys = { CHORDS[hub.id] },
			run = function(cx)
				visit(cx, hub, true)
			end,
		})
		tern.command({
			id = "address_" .. hub.id,
			title = tern.i18n.t("command.address", { name = hubs.name(hub) }),
			group = group,
			icon = hub.icon,
			run = function(cx)
				askAddress(cx, hub)
			end,
		})
	end
end

registerCommands()

-- The sidebar panel is the one plugin surface that takes clicks, is always on screen and takes no pane room.
tern.ui.mount("hubs", {
	ui = "sidebar",
	slot = "sidebar.panel",
	model = model(),
	event = function(ev, cx)
		-- The second press of a double-click would open the page twice.
		if ev.ev ~= "click" or ev.clicks ~= 1 then
			return
		end
		if ev.key == "panel" then
			togglePanel(cx)
			return
		end
		for _, hub in hubs.HUBS do
			if ev.key == hub.id then
				visit(cx, hub, false)
			end
		end
	end,
})

tern.on("locale", function()
	registerCommands()
	publish()
end)

poll()
