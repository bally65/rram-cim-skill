#!/bin/sh
# Run from a generated build directory. A local Sky130A technology file is required.
set -eu
: "${MAGIC_TECH:?Set MAGIC_TECH to the full path of your sky130A.tech file}"
test -r "$MAGIC_TECH"
case "$1" in
  ram4|slim5|slim6|pack5|pack6|slimF6|slimD7|slimD8) name=$1 ;;
  *) echo "Unknown macro name" >&2; exit 2 ;;
esac
cd cells
cat >"$name".tcl <<TCL
drc off
gds readonly true
gds rescale true
gds read $name.gds
load $name
select top cell
expand
extract all
ext2spice lvs
ext2spice cthresh 0.01
ext2spice -o $name.pex
quit -noprompt
TCL
magic -dnull -noconsole -T "$MAGIC_TECH" <"$name".tcl >"$name".pexlog 2>&1
test -s "$name.pex"
