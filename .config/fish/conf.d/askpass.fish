# Graphical password prompt for `sudo -A` (works without a terminal, e.g. Claude's ! prompt).
set -gx SUDO_ASKPASS /usr/lib/openssh/gnome-ssh-askpass
