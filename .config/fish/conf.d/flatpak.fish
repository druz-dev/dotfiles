# Static replacement for /usr/share/fish/vendor_conf.d/flatpak.fish (skips a 10 ms flatpak call)
for dir in /var/lib/flatpak/exports/share $HOME/.local/share/flatpak/exports/share
    contains $dir $XDG_DATA_DIRS; or set -gx --path XDG_DATA_DIRS $dir $XDG_DATA_DIRS
end
