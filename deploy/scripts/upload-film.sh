#!/bin/sh
# Puts the film on the server. It is too heavy for git (about 54 MB), so it is not part of
# a deploy: it is copied once into the folder Caddy serves, and deploys leave it alone.
#
#   deploy/scripts/upload-film.sh FOLDER SERVER [SSH_KEY]
#
# FOLDER holds en-1080.mp4, en-720.mp4, ar-1080.mp4 and ar-720.mp4, and its name is the film's
# version, e.g. apps/dashboard/public/film/2027-01b. Browsers keep a version for a year, so a
# changed film needs a new folder name, and the same name in FilmSection.vue.
set -eu
SRC=${1:?folder with the film}
HOST=${2:?server address}
KEY=${3:-$HOME/.ssh/atrigrid_admin}
# The server's own host key file when there is one, else the usual one.
HOSTS=$HOME/.ssh/atrigrid_known_hosts
[ -f "$HOSTS" ] || HOSTS=$HOME/.ssh/known_hosts
VERSION=$(basename "$SRC")
case "$VERSION" in *[!A-Za-z0-9.-]* | '') echo "odd folder name: $VERSION" >&2; exit 1 ;; esac
cd "$SRC"
for f in en-1080.mp4 en-720.mp4 ar-1080.mp4 ar-720.mp4; do
  [ -s "$f" ] || { echo "missing: $SRC/$f" >&2; exit 1; }
done
# Unpacked beside its final place, checked, then renamed: a visitor never gets half a film.
sums=$(sha256sum ./*-1080.mp4 ./*-720.mp4)
tar -cf - ./*-1080.mp4 ./*-720.mp4 | ssh -i "$KEY" -o IdentitiesOnly=yes -o UserKnownHostsFile="$HOSTS" "admin@$HOST" "sudo sh -eu -c '
  root=\$(docker volume inspect -f \"{{.Mountpoint}}\" atrigrid_site)/film
  [ ! -e \"\$root/$VERSION\" ] || { echo \"$VERSION is already on the server\" >&2; exit 1; }
  rm -rf \"\$root/$VERSION.next\"; mkdir -p \"\$root/$VERSION.next\"; cd \"\$root/$VERSION.next\"
  tar -xf - --no-same-owner; chmod 644 ./*.mp4; echo \"$sums\" | sha256sum -c -
  mv \"\$root/$VERSION.next\" \"\$root/$VERSION\"'"
echo "film $VERSION is on the server"
