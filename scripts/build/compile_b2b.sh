#!/bin/bash
# Run "Generate Compile Data" for the B2B Pricelist ONLY (browser already on CMT Admin)
playwright-cli snapshot > /tmp/c0.txt 2>&1
B=$(grep -o 'button "Back to dashboard" \[ref=[a-z0-9]*\]' /tmp/c0.txt | grep -o 'ref=[a-z0-9]*' | cut -d= -f2)
[ -n "$B" ] && { playwright-cli click $B >/dev/null 2>&1; sleep 4; playwright-cli snapshot > /tmp/c0.txt 2>&1; }
E=$(grep -o 'link "EPC Jobs" \[ref=[a-z0-9]*\]' /tmp/c0.txt | grep -o 'ref=[a-z0-9]*' | cut -d= -f2)
playwright-cli click $E >/dev/null 2>&1; sleep 6
playwright-cli snapshot > /tmp/c1.txt 2>&1
S=$(grep -A6 'link "Generate Compile Data"' /tmp/c1.txt | grep -o 'button "Start" \[ref=[a-z0-9]*\]' | head -1 | grep -o 'ref=[a-z0-9]*' | cut -d= -f2)
playwright-cli click $S >/dev/null 2>&1; sleep 4
playwright-cli snapshot > /tmp/c2.txt 2>&1
C=$(sed -n '/dialog \[ref/,$p' /tmp/c2.txt | grep -E 'combobox "[0-9]+ PriceList Selected"' | grep -oE 'ref=[a-z0-9]+' | cut -d= -f2 | head -1)
for i in 1 2 3; do
  playwright-cli click $C >/dev/null 2>&1; sleep 2
  playwright-cli snapshot > /tmp/c3.txt 2>&1
  O=$(grep -E 'option "B2B Pricelist"' /tmp/c3.txt | grep -oE 'ref=[a-z0-9]+' | cut -d= -f2 | head -1)
  [ -n "$O" ] && break
done
playwright-cli click $O >/dev/null 2>&1; sleep 2
playwright-cli snapshot > /tmp/c4.txt 2>&1
NSEL=$(grep -oE 'combobox "[0-9]+ PriceList Selected"' /tmp/c4.txt)
SEL=$(sed -n '/Selected Options/,+6p' /tmp/c4.txt | grep -oE 'option "[^"]+"' | tr '\n' ' ')
echo "$NSEL :: $SEL"
if [ "$NSEL" = 'combobox "1 PriceList Selected"' ] && echo "$SEL" | grep -q 'B2B Pricelist'; then
  ST=$(sed -n '/dialog \[ref/,$p' /tmp/c4.txt | grep -o 'button "Start" \[ref=[a-z0-9]*\]' | tail -1 | grep -o 'ref=[a-z0-9]*' | cut -d= -f2)
  playwright-cli click $ST >/dev/null 2>&1; echo STARTED
else
  echo "NOT STARTED (selection mismatch)"
fi
