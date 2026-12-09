function nvim
    kitty @ set-spacing padding=0
    command nvim $argv
    kitty @ set-spacing padding=default
end

if status is-interactive
    # Commands to run in interactive sessions can go here
    alias vim=nvim
    alias ls=exa
    set -x EDITOR nvim
    set -x VISUAL nvim

    set fish_greeting
end

# Start x at login
if status is-login
    if test -z "$DISPLAY" -a "$XDG_VTNR" = 1
        exec startx -- -keeptty
    end
end

# Initialize zoxide using the installed version and current fish APIs.
if status is-interactive; and type -q zoxide
    zoxide init fish | source
end
