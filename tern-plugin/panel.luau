--!strict
-- The hubs pane, drawn from the host block's model. Unhandled clicks go to the host with the node's key.

local function node(ui: tern.PaneUI, key: string, parent: string, tag: string, class: string, text: string?)
	ui.el(key, parent, tag)
	ui.classes(key, class)
	if text then
		ui.text(key, text)
	end
end

local function draw(ui: tern.PaneUI, model: any)
	node(ui, "root", "", "div", "hubs-pane")
	for _, hub in model.hubs do
		local id: string = hub.id
		node(ui, id, "root", "div", "hubs-hub")
		node(ui, id .. ".head", id, "div", "hubs-head")
		node(ui, id .. ".icon", id .. ".head", "span", "hubs-glyph")
		ui.icon(id .. ".icon", hub.icon)
		node(ui, id .. ".name", id .. ".head", "span", "hubs-title", hub.name)
		node(ui, id .. ".note", id .. ".head", "span", if hub.down then "hubs-note warn" else "hubs-note", hub.note)
		node(ui, "open:" .. id, id .. ".head", "button", "hubs-open", model.open)
		if hub.down then
			ui.attr("open:" .. id, "disabled", "")
		else
			ui.bind("open:" .. id, "click")
		end
		for _, review in hub.reviews do
			local row: string = "review:" .. review.id
			node(ui, row, id, "button", "hubs-review")
			node(ui, row .. ".name", row, "span", "hubs-review-name", review.name)
			if review.answered then
				node(ui, row .. ".answered", row, "span", "hubs-answered", model.answered)
			end
			node(ui, row .. ".summary", row, "span", "hubs-summary", review.summary)
			ui.bind(row, "click")
		end
	end
end

return {
	mount = draw,
	update = function(ui: tern.PaneUI, model: any)
		ui.remove("root")
		draw(ui, model)
	end,
}
