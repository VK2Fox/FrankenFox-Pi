#!/bin/bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
mkdir -p radio
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
build() {
  local repo=$1 pin=$2 sub=$3 exe=$4
  local src="$work/$repo"
  git init -q "$src"
  git -C "$src" fetch --depth=1 "https://github.com/g4klx/$repo.git" "$pin"
  git -C "$src" checkout --detach FETCH_HEAD
  [[ $(git -C "$src" rev-parse HEAD) == "$pin" ]]
  make -C "$src/$sub" -j2 "$exe"
  install -m 755 "$src/$sub/$exe" "radio/$exe"
  git -C "$src" archive --format=tar.gz --prefix="$repo-source/" -o "$(pwd)/radio/$repo-source.tar.gz" "$pin"
  git -C "$src" ls-tree -r --name-only "$pin" | grep -iE '(^|/)(copying|licen[cs]e)(\.|$)'
  printf '%s %s\n' "$repo" "$pin" >>radio/GATEWAY_COMMITS
  install -m 644 "$src/$sub/$exe.ini" "radio/$exe.ini"
  if [[ "$exe" == P25Gateway ]]; then make -C "$src/P25Parrot" -j2 P25Parrot; install -m 755 "$src/P25Parrot/P25Parrot" radio/P25Parrot; fi
  if [[ -d "$src/$sub/Audio" ]]; then mkdir -p "radio/$exe-Audio"; cp -a "$src/$sub/Audio/." "radio/$exe-Audio/"; fi
}
: >radio/GATEWAY_COMMITS
build DMRGateway 45135141068e2f3581806c5c1600237841daa93e . DMRGateway
build P25Clients 0e549af0ff32ce2ca5c3f8ab499e75ee1f853241 P25Gateway P25Gateway
build YSFClients 27c62771328af0283a54346c113bfee9936944a4 YSFGateway YSFGateway
build NXDNClients 539c393dbad4c26d023c7bd0faabf8b2d3c52a0c NXDNGateway NXDNGateway
