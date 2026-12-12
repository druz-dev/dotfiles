-- Hyprland 0.57 Lua config (ported from hyprland.conf)

---- MONITORS ----
hl.monitor({ output = "desc:Dell Inc. DELL P2723DE 2SZFH14", mode = "preferred", position = "0x0", scale = 1.0 })
hl.monitor({ output = "desc:Dell Inc. DELL P2723DE JRZFH14", mode = "preferred", position = "2560x0", scale = 1.0 })
hl.monitor({
	output = "desc:LG Electronics LG SIGNAGE 0x01010101",
	mode = "1920x1080@60",
	position = "auto",
	scale = 1.0,
})
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = 1.0 })
hl.monitor({ output = "eDP-1", mode = "preferred", position = "auto", scale = 1.25 })

---- PROGRAMS ----
local terminal = "alacritty msg create-window || alacritty"
local fileManager = "nautilus"
local browser = "firefox"
local menu = "fuzzel"

---- ENVIRONMENT ----
local env = {
	XDG_SESSION_TYPE = "wayland",
	MOZ_ENABLE_WAYLAND = "1",
	GDK_BACKEND = "wayland,x11",
	QT_QPA_PLATFORM = "wayland;xcb",
	SDL_VIDEODRIVER = "wayland",
	CLUTTER_BACKEND = "wayland",
	ELECTRON_OZONE_PLATFORM_HINT = "wayland",
	-- force_zero_scaling + scale 1: XWayland apps sharp (slightly small on the 1.25 panel)
	GDK_SCALE = "1",
	QT_SCALE_FACTOR = "1",
	SUDO_ASKPASS = "/usr/lib/openssh/gnome-ssh-askpass",
	XCURSOR_THEME = "Yaru",
	HYPRCURSOR_THEME = "Yaru",
	XCURSOR_SIZE = "24",
	HYPRCURSOR_SIZE = "24",
}
for k, v in pairs(env) do
	hl.env(k, v)
end

---- AUTOSTART ----
hl.on("hyprland.start", function()
	hl.exec_cmd("ln -sf $XDG_RUNTIME_DIR/hypr /tmp/hypr")
	hl.exec_cmd("cd ~ && alacritty --daemon")
	hl.exec_cmd("~/.config/waybar/launch.sh")
	-- respawn hyprpaper if it crashes (e.g. on monitor hotplug)
	-- hl.exec_cmd("sleep 1 && while :; do hyprpaper; sleep 1; done")
	hl.exec_cmd("sleep 1 && while :; do shaderwall; sleep 1; done")
	hl.exec_cmd("~/.config/waybar/slack-status.py")
	hl.exec_cmd("hyprsunset")
	hl.exec_cmd("hypridle")
	hl.exec_cmd("~/.local/bin/polkit-agent-loop")
	hl.exec_cmd("systemctl --user import-environment PATH WAYLAND_DISPLAY XDG_CURRENT_DESKTOP XCURSOR_THEME XCURSOR_SIZE HYPRCURSOR_THEME HYPRCURSOR_SIZE SUDO_ASKPASS")
	hl.exec_cmd("dbus-update-activation-environment --systemd PATH WAYLAND_DISPLAY XDG_CURRENT_DESKTOP=Hyprland XCURSOR_THEME XCURSOR_SIZE HYPRCURSOR_THEME HYPRCURSOR_SIZE SUDO_ASKPASS")
end)

---- LOOK AND FEEL ----
hl.config({
	xwayland = { force_zero_scaling = true },
	cursor = { no_hardware_cursors = true },

	general = {
		gaps_in = 1,
		gaps_out = 0,
		border_size = 1,
		col = {
			active_border = "rgba(7555ffee)",
			inactive_border = "rgba(00000044)",
		},
		resize_on_border = false,
		allow_tearing = false,
		layout = "dwindle",
	},

	decoration = {
		shadow = { enabled = true, range = 30, render_power = 3, color = "rgba(00000044)" },
		blur = { enabled = true, size = 2, passes = 4, variant = "kawase" },
	},

	animations = { enabled = true },

	dwindle = { preserve_split = true },
	master = { new_status = "master" },

	misc = {
		force_default_wallpaper = 0,
		disable_hyprland_logo = true,
	},

	input = {
		kb_layout = "us,no",
		kb_options = "ctrl:nocaps",
		follow_mouse = 1,
		sensitivity = 0,
		touchpad = { natural_scroll = true },
	},
})

-- Speed = tenths of a second. Follows Material 3 / NN/g motion guidance:
-- enter = decelerate ~200-250 ms, exit = accelerate and ~40% shorter,
-- on-screen moves = standard curve, feedback (borders) ~100 ms.
hl.curve("decel", { type = "bezier", points = { { 0.05, 0.7 }, { 0.1, 1 } } }) -- M3 emphasized decelerate
hl.curve("quint", { type = "bezier", points = { { 0.23, 1 }, { 0.32, 1 } } }) -- easeOutQuint
hl.curve("standard", { type = "bezier", points = { { 0.2, 0 }, { 0, 1 } } }) -- M3 standard
hl.curve("accel", { type = "bezier", points = { { 0.3, 0 }, { 0.8, 0.15 } } }) -- M3 emphasized accelerate

hl.animation({ leaf = "global", enabled = true, speed = 2.5, bezier = "standard" })
hl.animation({ leaf = "border", enabled = true, speed = 1, bezier = "standard" })
hl.animation({ leaf = "windows", enabled = true, speed = 2.5, bezier = "quint" })
hl.animation({ leaf = "windowsIn", enabled = true, speed = 2.2, bezier = "decel", style = "popin 90%" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 0.9, bezier = "quint", style = "popin 90%" })
hl.animation({ leaf = "windowsMove", enabled = true, speed = 2.5, bezier = "quint" })
hl.animation({ leaf = "fadeIn", enabled = true, speed = 1.8, bezier = "decel" })
hl.animation({ leaf = "fadeOut", enabled = true, speed = 0.9, bezier = "quint" })
hl.animation({ leaf = "fade", enabled = true, speed = 1.5, bezier = "standard" })
hl.animation({ leaf = "layersIn", enabled = true, speed = 1.8, bezier = "decel", style = "popin 95%" })
hl.animation({ leaf = "layersOut", enabled = true, speed = 0.8, bezier = "quint", style = "fade" })
hl.animation({ leaf = "fadeLayersIn", enabled = true, speed = 1.5, bezier = "decel" })
hl.animation({ leaf = "fadeLayersOut", enabled = true, speed = 0.8, bezier = "quint" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 2.2, bezier = "quint", style = "slide" })
hl.animation({ leaf = "specialWorkspace", enabled = true, speed = 2.2, bezier = "quint", style = "slidevert" })

hl.device({ name = "epic-mouse-v1", sensitivity = -0.5 })

---- WORKSPACES ----
local JRZ = "desc:Dell Inc. DELL P2723DE JRZFH14" -- HDMI: z x c
local SZF = "desc:Dell Inc. DELL P2723DE 2SZFH14" -- DP/USB primary: y u i o p

-- { key, monitor, default } ; index = workspace id
local letterWs = {
	{ "z", JRZ, true },
	{ "x", JRZ },
	{ "c", JRZ },
	{ "y", SZF },
	{ "u", SZF, true },
	{ "i", SZF },
	{ "o", SZF },
	{ "p", SZF },
}
local keys = {}
for id, w in ipairs(letterWs) do
	hl.workspace_rule({
		workspace = tostring(id),
		default_name = w[1],
		monitor = w[2],
		default = w[3] or false,
		persistent = true,
	})
	keys[id] = w[1]
end
-- Numbered workspaces 9..18 on keys 1..9,0
for n = 1, 10 do
	local id, key = 8 + n, tostring(n % 10)
	hl.workspace_rule({ workspace = tostring(id), default_name = key })
	keys[id] = key
end

---- KEYBINDINGS ----
local mod = "SUPER"
local function b(k, fn, opts)
	hl.bind(mod .. " + " .. k, fn, opts)
end

b("return", hl.dsp.exec_cmd(terminal))
b("backspace", hl.dsp.exec_cmd(browser))
b("SHIFT + Q", hl.dsp.window.close())
b("E", hl.dsp.exec_cmd(fileManager))
b("V", hl.dsp.window.float({ action = "toggle" }))
b("D", hl.dsp.exec_cmd(menu))
b("F", hl.dsp.window.fullscreen())
b("S", hl.dsp.layout("togglesplit"))
b("SHIFT + S", hl.dsp.exec_cmd('grim -g "$(slurp)" - | wl-copy'))
b("W", hl.dsp.window.pseudo())
b("SHIFT + E", hl.dsp.exit())
b("SHIFT + R", hl.dsp.reload_config())

b("period", hl.dsp.exec_cmd("hyprctl switchxkblayout all 0"))
b("comma", hl.dsp.exec_cmd("hyprctl switchxkblayout all 1"))
b("SHIFT + period", hl.dsp.exec_cmd("hyprlock-live --grace 600"))

local dirs = { h = "left", l = "right", k = "up", j = "down" }
for key, dir in pairs(dirs) do
	b(key, hl.dsp.focus({ direction = dir }))
	b("SHIFT + " .. key, hl.dsp.window.move({ direction = dir }))
end

for id, key in pairs(keys) do
	b(key, hl.dsp.focus({ workspace = id }))
	b("SHIFT + " .. key, hl.dsp.window.move({ workspace = id, follow = false }))
end

b("A", hl.dsp.workspace.toggle_special("magic"))
b("SHIFT + A", hl.dsp.window.move({ workspace = "special:magic" }))

b("mouse_down", hl.dsp.focus({ workspace = "e+1" }))
b("mouse_up", hl.dsp.focus({ workspace = "e-1" }))

b("mouse:272", hl.dsp.window.drag(), { mouse = true })
b("SHIFT + mouse:272", hl.dsp.window.resize(), { mouse = true })

-- With zero outputs (lid closed + undocked) Hyprland ignores the eDP-1 rule until a reload.
local ensureScreen = "sleep 1; hyprctl -j monitors | jq -e 'length > 0' >/dev/null || hyprctl reload"

-- Lid: disable laptop panel when closed
hl.bind("switch:on:Lid Switch", function()
	hl.monitor({ output = "eDP-1", disabled = true })
end, { locked = true })
hl.bind("switch:off:Lid Switch", function()
	hl.monitor({ output = "eDP-1", mode = "preferred", position = "auto", scale = 1.25 })
	hl.exec_cmd(ensureScreen)
end, { locked = true })

local media = { locked = true, repeating = true }
local volOsd = " && osd vol $(wpctl get-volume @DEFAULT_AUDIO_SINK@ | awk '{print int($2*100)}')"
local briOsd = " && osd bri $(brightnessctl -m | cut -d, -f4 | tr -d %)"
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%+" .. volOsd), media)
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-" .. volOsd), media)
hl.bind("XF86AudioMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"), media)
hl.bind("XF86AudioMicMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"), media)
hl.bind("XF86MonBrightnessUp", hl.dsp.exec_cmd("brightnessctl s --min-value=1 --exponent=4 7%+" .. briOsd), media)
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("brightnessctl s --min-value=1 --exponent=4 7%-" .. briOsd), media)

hl.bind("XF86AudioNext", hl.dsp.exec_cmd("playerctl next"), { locked = true })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPrev", hl.dsp.exec_cmd("playerctl previous"), { locked = true })

---- RULES ----
-- feh (XWayland): float, cap to an inset on 2560x1440, never blur/dim pixels
hl.window_rule({
	name = "feh-image-viewer",
	match = { class = "^feh$" },
	float = true,
	center = true,
	max_size = "2400 1340",
	no_blur = true,
	no_dim = true,
	idle_inhibit = "fullscreen",
})

-- hyprlock-blur overlay: blur the live desktop under the lock screen
hl.layer_rule({
	name = "lockblur",
	match = { namespace = "^lockblur$" },
	blur = true,
})

-- waybar quick-settings panel
hl.layer_rule({
	name = "quicksettings",
	match = { namespace = "^quicksettings$" },
	blur = true,
	ignore_alpha = 0.5,
})

---- DOCKING ----
hl.on("monitor.removed", function(removed)
	-- Undocked (possibly while locked, lid-closed rule left eDP-1 off): if no other
	-- output remains, bring the laptop panel back.
	for _, m in ipairs(hl.get_monitors()) do
		if m.name ~= (removed and removed.name) and m.name ~= "eDP-1" then
			return
		end
	end
	hl.monitor({ output = "eDP-1", mode = "preferred", position = "auto", scale = 1.25 })
	hl.exec_cmd(ensureScreen)
end)

-- Touchpad: 3-finger swipe between workspaces
hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })

-- Never idle/lock while something is fullscreen (video, presentations)
hl.window_rule({ name = "fullscreen-inhibit", match = { class = ".*" }, idle_inhibit = "fullscreen" })

-- Firefox picture-in-picture: small, floating, on every workspace
hl.window_rule({
	name = "firefox-pip",
	match = { title = "^Picture-in-Picture$" },
	float = true,
	pin = true,
	size = "640 360",
	move = "100%-660 100%-380",
})

-- Teams/Slack/Firefox screen-sharing indicators: keep them out of the tiling
hl.window_rule({
	name = "share-indicators",
	match = { title = "^(.*is sharing (your screen|a window)\\.?|Firefox . Sharing Indicator)$" },
	float = true,
	pin = true,
	no_initial_focus = true,
})

-- kitty: open as a centered floating window instead of filling the tile
hl.window_rule({
	name = "kitty-floating",
	match = { class = "^kitty$" },
	float = true,
	center = true,
	size = "1000 600",
})
