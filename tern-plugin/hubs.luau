--!strict
-- The two hubs, shared by the window half (polling, sidebar) and the host half (the pane).
-- The window writes what the last poll found to `tern.kv` "status"; the pane only reads it.

export type Hub = { id: string, icon: string, default: string, health: string }
export type Review = { id: string, name: string, summary: string, answered: boolean }
export type Status = { down: boolean, reviews: number?, waiting: { Review }? }

local HUBS: { Hub } = {
	{ id = "asset", icon = "box", default = "http://127.0.0.1:8765/", health = "/api/review-queue" },
	{ id = "game", icon = "kanban", default = "http://127.0.0.1:4174/", health = "/api/health" },
}

local function isAddress(url: string): boolean
	return string.match(string.lower(url), "^https?://[^/?#%s]+") ~= nil
end

local function address(hub: Hub): string
	local set = tern.kv.get("url." .. hub.id)
	if type(set) == "string" and isAddress(set) then
		return set
	end
	return hub.default
end

return {
	HUBS = HUBS,
	isAddress = isAddress,
	address = address,
	name = function(hub: Hub): string
		return tern.i18n.t(hub.id .. ".name")
	end,
}
