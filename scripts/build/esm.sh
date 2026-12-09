#!/bin/bash
# helpers for the ESM journey screenshots
SHOTS=/workspace/Atlas/design/shots
snap() { playwright-cli snapshot > /tmp/es.txt 2>&1; }
ref() { grep -o "$1 \[ref=[a-z0-9]*\]" /tmp/es.txt | ${2:-head} -1 | grep -o 'ref=[a-z0-9]*' | cut -d= -f2; }
click() { playwright-cli click "$1" >/dev/null 2>&1; }
shot() { playwright-cli screenshot --filename=$SHOTS/$1 >/dev/null 2>&1; echo "shot $1"; }
addcard() { # add the product card whose title matches $1
  snap; L=$(grep -n "$1" /tmp/es.txt | head -1 | cut -d: -f1)
  B=$(tail -n +$L /tmp/es.txt | grep -o 'button "+Add to Cart" \[ref=[a-z0-9]*\]' | head -1 | grep -o 'ref=[a-z0-9]*' | cut -d= -f2)
  click $B; sleep 8; snap; grep -oE 'button "Preview Cart \([0-9]+\)"' /tmp/es.txt
}
open_esm() { snap; B=$(ref 'button "Configure Enterprise Quote"'); click $B; sleep 35; playwright-cli resize 1600 1000 >/dev/null 2>&1; sleep 3; snap; L=$(grep -oE 'tab "Location \([0-9]+\)" \[ref=[a-z0-9]+\]' /tmp/es.txt | grep -oE 'ref=[a-z0-9]+' | cut -d= -f2); click $L; sleep 8; }
pick_site() { playwright-cli mousemove 60 $1 >/dev/null 2>&1; playwright-cli mousedown >/dev/null 2>&1; playwright-cli mouseup >/dev/null 2>&1; sleep 2; snap; grep -oE 'button "View Selected \([0-9]\)"' /tmp/es.txt; }
open_picker() { snap; B=$(ref 'button "Add Products"' tail); click $B; sleep 30; }
search_add() { snap; S=$(grep -A2 'Selected Locations' /tmp/es.txt | grep -oE 'combobox "Search" \[ref=[a-z0-9]+\]|textbox "Search" \[ref=[a-z0-9]+\]' | head -1 | grep -oE 'ref=[a-z0-9]+' | cut -d= -f2); [ -z "$S" ] && S=$(grep -oE '(searchbox|textbox|combobox) "Search" \[ref=[a-z0-9]+\]' /tmp/es.txt | tail -1 | grep -oE 'ref=[a-z0-9]+' | cut -d= -f2); playwright-cli fill $S "$1" >/dev/null 2>&1; playwright-cli press Enter >/dev/null 2>&1; sleep 12; addcard "$2"; }
to_config() { snap; B=$(ref 'button "Add to Configuration Cart"'); click $B; sleep 45; }
to_site() { snap; B=$(grep -oE 'button "Add Products to [0-9]+ Locations?" \[ref=[a-z0-9]+\]' /tmp/es.txt | grep -oE 'ref=[a-z0-9]+' | cut -d= -f2); click $B; sleep 45; }
