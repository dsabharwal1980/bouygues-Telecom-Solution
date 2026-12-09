#!/bin/bash
# Clear Managed Platform Cache from CMT Administration (browser already on CMT Admin), then park the browser.
sleep 10
playwright-cli snapshot > /tmp/k0.txt 2>&1
B=$(grep -o 'button "Back to dashboard" \[ref=[a-z0-9]*\]' /tmp/k0.txt | grep -o 'ref=[a-z0-9]*' | cut -d= -f2)
[ -n "$B" ] && { playwright-cli click $B >/dev/null 2>&1; sleep 4; playwright-cli snapshot > /tmp/k0.txt 2>&1; }
E=$(grep -o 'link "Maintenance Jobs" \[ref=[a-z0-9]*\]' /tmp/k0.txt | grep -o 'ref=[a-z0-9]*' | cut -d= -f2)
playwright-cli click $E >/dev/null 2>&1; sleep 6
playwright-cli snapshot > /tmp/k1.txt 2>&1
R=$(grep -A6 'link "Clear Managed Platform Cache"' /tmp/k1.txt | grep -o 'button "Start" \[ref=[a-z0-9]*\]' | head -1 | grep -o 'ref=[a-z0-9]*' | cut -d= -f2)
playwright-cli click $R >/dev/null 2>&1; sleep 3
playwright-cli snapshot > /tmp/k2.txt 2>&1
OK=$(sed -n '/dialog \[ref/,$p' /tmp/k2.txt | grep -o 'button "OK" \[ref=[a-z0-9]*\]' | tail -1 | grep -o 'ref=[a-z0-9]*' | cut -d= -f2)
[ -n "$OK" ] && playwright-cli click $OK >/dev/null 2>&1 && echo "cache cleared" || echo "CLEAR NOT CONFIRMED"
sleep 15
playwright-cli goto about:blank >/dev/null 2>&1
