--!strict
tern.command({
    id = "open",
    title = "GameDevHub: Open ProjectMap",
    icon = "branch",
    run = function(cx)
        local pane = cx:new_block("gamedevhub-map.director", nil, "tab")
        if not pane then
            cx:toast("error", "Could not open ProjectMap.", "Install the gamedevhub-map plugin in this Tern instance.")
        end
    end,
})
