--!strict
-- The sidebar row. The window entry sends the whole model; `patch` writes it onto fixed nodes.

local function patch(ui: tern.PaneUI, model: any)
	ui.attr("panel", "title", model.panel)
	for _, hub in model.hubs do
		local key: string = hub.id
		ui.classes(key, if hub.down then "hubs-btn down" else "hubs-btn")
		ui.attr(key, "title", hub.tip)
		ui.text(key .. ".name", hub.name)
		if hub.counted then
			ui.text(key .. ".count", hub.count)
			ui.classes(key .. ".count", if hub.count == "" then "hubs-count" else "hubs-count on")
			ui.attr(key, "data-count", hub.count)
		end
	end
end

return {
	mount = function(ui: tern.PaneUI, model: any)
		ui.el("bar", "", "div")
		ui.classes("bar", "hubs-bar")
		for _, hub in model.hubs do
			local key: string = hub.id
			ui.el(key, "bar", "button")
			ui.attr(key, "data-hub", key)
			ui.el(key .. ".icon", key, "span")
			ui.icon(key .. ".icon", hub.icon)
			ui.el(key .. ".name", key, "span")
			ui.classes(key .. ".name", "hubs-name")
			if hub.counted then
				ui.el(key .. ".count", key, "span")
			end
			ui.bind(key, "click")
		end
		ui.el("panel", "bar", "button")
		ui.classes("panel", "hubs-btn hubs-panel")
		ui.el("panel.icon", "panel", "span")
		ui.icon("panel.icon", "dock-right")
		ui.bind("panel", "click")
		patch(ui, model)
	end,
	update = patch,
}
