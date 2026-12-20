# Updater FNIRSI 1013D – návod na príkazy z konzoly (od v0.06m)

Konzola = USB terminál updatera (USB CDC, v Linuxe `/dev/ttyACM0`). Ovláda sa z PC klientom `pc_tools/updater_term.py`
(potrebuje `pip install pyserial`). Updater musí bežať a prístroj musí byť pripojený káblom USB.

## 1. Ako sa príkazy zadávajú

```bash
cd ~/Desktop/Fnirsi_1013d/FNIRSI_1013D_Firmware-main/fnirsi_1013d_updater/pc_tools
python3 updater_term.py /dev/ttyACM0 cmd "<príkaz>"                 # jeden príkaz, vypíše odpoveď
python3 updater_term.py /dev/ttyACM0 put <súbor v PC> "<cesta na SD>" # súbor z PC na SD kartu prístroja
python3 updater_term.py /dev/ttyACM0 get "<cesta na SD>" <súbor v PC> # súbor z SD karty do PC
```

- Každá odpoveď končí riadkom `#OK` alebo `#ERR`, potom `#END`. Klient vráti kód 0 (OK) alebo 2 (chyba).
- Ďalšie riadky odpovede: `#WARN` upozornenie, `#ASK` otázka na obrazovke prístroja (odpovedá sa ťuknutím, Cancel = `#ERR`),
  `#PROGRESS` priebeh, `#LCD`, `#TP`, `#CFG`, `#SPI` údaje.
- Cesty na SD: `firmware Atlan & PECO/...`, oddeľovač `/` alebo `\`. Cestu s medzerami daj celú do úvodzoviek
  (celý príkaz je v jedných úvodzovkách, stačí to).
- **`-y`** = bez otázky. Príkazy, ktoré zapisujú (upload, cfg put / byte, lcd save, tp save, reserve extend), bez `-y`
  len vypíšu, čo by urobili, alebo sa pýtajú na obrazovke. Najprv vždy bez `-y`, prečítať `#WARN`, potom s `-y`.
- Do dotykového radiča (GT911) a do pôvodnej SPI flash FNIRSI sa **nikdy nezapisuje**, len číta.
- Po otvorení portu updater sám pošle `#READY DSO1013D-updater v0.06m` (s `rescue` na konci, keď terminál zapol sám, pozri bod 4).
- Každý príkaz a jeho výsledok sa zapisuje do `BACKUP/console_log.txt` na SD (okrem `ping` a `stat`); nad 64 KB → `console_log.old`.
  Prezrieť: `cmd "cat BACKUP/console_log.txt"`.
- **Zápis firmvéru (upload, FPGA Upload) začne len pri batérii aspoň 50 % alebo s nabíjačkou** (inak `#ERR battery low`).
  Keď batéria klesne počas zápisu, zápis pokračuje.

### 1.1 Bez skriptu – ľubovoľný sériový terminál

Konzola funguje aj bez `updater_term.py` a bez budúcej PC aplikácie, v ktoromkoľvek sériovom termináli
(Linux `picocom`, `minicom`, `screen`; Windows PuTTY, Tera Term). Nastavenie 115200 8N1 (rýchlosť je vlastne jedno, ide o USB),
koniec riadku CR alebo LF. Príkazy sa píšu rovnako ako v úvodzovkách za `cmd`, odpoveď končí `#OK` / `#ERR` a `#END`.

```bash
picocom -b 115200 --omap crlf --echo /dev/ttyACM0      # koniec: Ctrl+A Ctrl+X
```
- Funguje všetko textové: `h`, `i`, `bat`, `stat`, `ls`, `cat`, `cfg show`, `lcd …`, `tp test`, `upload … -y`, `opt` …
- **`put` a `get` nie** – prenášajú binárne dáta po blokoch s potvrdením a CRC, na to treba `updater_term.py` (alebo aplikáciu).
  Textový súbor sa dá prezrieť cez `cat`.
- Ak terminál príkazy nevypisuje, zapni lokálne echo (v picocom `--echo`, v PuTTY Local echo: Force on).

## 2. Odporúčaná postupnosť

### 2.1 Vždy na začiatku – zistiť stav

```bash
python3 updater_term.py /dev/ttyACM0 cmd "h"        # zoznam príkazov tejto verzie updatera
python3 updater_term.py /dev/ttyACM0 cmd "i"        # verzie updatera, FPGA, SD karty, súborov na SD a v prístroji
python3 updater_term.py /dev/ttyACM0 cmd "cfg show" # sektor 710: časovanie displeja, zrkadlenie dotyku, platnosť
python3 updater_term.py /dev/ttyACM0 cmd "bat"      # batéria, či je možný zápis
python3 updater_term.py /dev/ttyACM0 cmd "stat"     # stav v jednom riadku (pre PC aplikáciu)
```

### 2.2 Záloha pred akýmkoľvek zápisom

```bash
python3 updater_term.py /dev/ttyACM0 cmd "cfg get -y"     # sektor 710 -> firmware Atlan & PECO/TP_Screen.bin
python3 updater_term.py /dev/ttyACM0 get "firmware Atlan & PECO/TP_Screen.bin" TP_Screen.bin
python3 updater_term.py /dev/ttyACM0 cmd "spi id"         # je pripojená pôvodná flash FNIRSI?
python3 updater_term.py /dev/ttyACM0 cmd "spi dump"       # celá flash 2x prečítaná -> backup/fnirsi_flash.bin
python3 updater_term.py /dev/ttyACM0 cmd "tp cfg"         # konfigurácia GT911 len čítaním -> backup/gt911_config.bin
```

### 2.3 Displej posunutý alebo orezaný – centrovanie obrazu

Obrazec: od každého okraja 7 rámčekov po 10 px (0 červený, 10 oranžový, 20 žltý, 30 zelený, 40 tyrkysový, 50 modrý,
60 fialový) s číslami. **Správne = na všetkých štyroch okrajoch je celý vidieť červený rámček 0.**
Počas obrazca sa nekreslí čas ani batéria a dotyk sa ignoruje (od v0.06l).

1. Pozrieť aktuálny stav:
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd test"
   ```
2. Skúšať predvoľby v poradí **F, 2, 1, 3, 4, 5** (každá sa hneď ukáže, bez reštartu):
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset"      # zoznam predvolieb a ich hodnôt
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset F"    # F = časovanie nájdené v pôvodnej flash FNIRSI
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset 2"    # 1013D verzia 2 (štandard)
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset 1"    # 1013D verzia 1
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset 3"    # 1013D verzia 3 (posunutý)
   ```
   (4 = 1014D nová, 5 = 1014D stará.) **Neuložený náhľad sa po 60 s sám vráti** na pôvodné časovanie (ochrana,
   keby obraz zmizol) – do 60 s treba uložiť.
3. Keď niektorá predvoľba sedí, uložiť:
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd save -y"     # do sektora 710 + checksum, platí od ďalšieho štartu
   ```
4. Len ak žiadna predvoľba nesedí – jemné doladenie. Pre každý okraj zapíš číslo prvého **celého** viditeľného rámčeka
   v poradí ľavý, pravý, horný, dolný:
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd edge 30 0 0 20"   # vľavo vidno celý až 30, hore celý 0, dole až 20
   ```
   Opakovať, kým nie sú všade nuly. Keď sa obraz posunie opačne, ďalší `lcd edge` smer sám otočí (`direction turned`).
   Priamo hodnoty (hex): `lcd timing 041E004A 041A0017`. Potom `lcd save -y`.
5. Ukončenie:
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd off"     # hlavná obrazovka, časovanie v použití ostáva (v0.06l)
   python3 updater_term.py /dev/ttyACM0 cmd "lcd undo"    # späť na časovanie zo štartu + hlavná obrazovka
   ```
6. `reboot` a znova `lcd test` – overiť, že uložené časovanie platí.

### 2.4 Dotyk nesedí (až po centrovaní displeja)

```bash
python3 updater_term.py /dev/ttyACM0 cmd "tp test"     # na obrazovke ťukať svietiace body 1..5 v poradí
```
- Body: 1 vľavo hore, 2 vpravo hore, 3 vpravo dole, 4 vľavo dole, 5 stred. Zelená značka = do 20 px, červená = mimo.
- Na konci vyhodnotenie: odchýlka, zistené zrkadlenie X / Y. 20 s bez dotyku = `#ERR timeout`, ľubovoľný znak z PC test ukončí.
- Keď test zistí zrkadlenie:
  ```bash
  python3 updater_term.py /dev/ttyACM0 cmd "tp save"     # vypíše, čo by zapísal
  python3 updater_term.py /dev/ttyACM0 cmd "tp save -y"  # 0x1C / 0x1D do sektora 710 (záloha, overenie)
  python3 updater_term.py /dev/ttyACM0 cmd "reboot"
  python3 updater_term.py /dev/ttyACM0 cmd "tp test"     # kontrola: touch OK
  ```

### 2.5 Nahratie firmvéru (napr. keď nefunguje dotyk a nedá sa ťukať Upload)

```bash
python3 updater_term.py /dev/ttyACM0 put "scope v1.01m0.bin" "firmware Atlan & PECO/scope v1.01m0.bin"
python3 updater_term.py /dev/ttyACM0 cmd "crc firmware Atlan & PECO/scope v1.01m0.bin"   # kontrola CRC32
python3 updater_term.py /dev/ttyACM0 cmd "upload scope"       # otázka na obrazovke (#ASK)
python3 updater_term.py /dev/ttyACM0 cmd "upload scope -y"    # bez otázky
python3 updater_term.py /dev/ttyACM0 cmd "scope"              # spustiť osciloskop
```
- `upload bootloader | updater | scope | cal | tp [súbor] [-y] [whole]` – to isté ako tlačidlo Upload (záloha, zápis,
  spätné čítanie). Bez súboru sa použije súbor vybraný v zozname, inak najnovší. Meno bez priečinka sa berie
  z `firmware Atlan & PECO`. `cal` zapíše len vstupné deliče, `cal whole` celý data.cal.
- FPGA Upload je len na obrazovke (potrebuje HW úpravu PC0..PC3).

### 2.6 Rezerva SD karty (8 MB)

```bash
python3 updater_term.py /dev/ttyACM0 cmd "reserve"            # stav: začiatok oddielu, čo by sa zachovalo / stratilo
python3 updater_term.py /dev/ttyACM0 cmd "reserve extend"     # len upozornenia (#WARN), nič nerobí
python3 updater_term.py /dev/ttyACM0 cmd "reserve extend -y"  # preformátuje FAT! najprv záloha karty do PC, batéria >= 50 %
```

### 2.7 Hodiny a nastavenia updatera

```bash
python3 updater_term.py /dev/ttyACM0 cmd "time"                          # #TIME 2026-12-20 10:30:00
python3 updater_term.py /dev/ttyACM0 cmd "time set $(date '+%Y-%m-%d %H:%M:%S')"   # hodiny podľa PC
python3 updater_term.py /dev/ttyACM0 cmd "opt"                           # #OPT brightness=30 verify=1 ...
python3 updater_term.py /dev/ttyACM0 cmd "opt brightness 60 -y"          # zmení a hneď uloží (sektor 712)
python3 updater_term.py /dev/ttyACM0 cmd "opt usb_serial 0"              # len upozornenie: bez terminálu niet záchrany z PC
```
Kľúče `opt`: `brightness` 0..100, `verify`, `backup`, `confirm`, `exit`, `usb_serial` 0 / 1, `photo` 0 BMP / 1 PNG / 2 obe.

## 3. Prehľad všetkých príkazov

| Príkaz | Popis | Zapisuje? |
|---|---|---|
| `h` (`?`, `help`) | zoznam príkazov | nie |
| `i` | info: updater, FPGA, SD karta, verzie súborov na SD a v prístroji | nie |
| `p` | snímka obrazovky do `\picture\NNNN.bmp / .png` (formát v Settings) | súbor na SD |
| `ls [priečinok]` | výpis: `D` dátum čas meno / `F` veľkosť dátum čas meno | nie |
| `cat <súbor>` | zobrazí súbor | nie |
| `crc <súbor>` | `#CRC crc32 veľkosť` (zlib CRC32) | nie |
| `rm <súbor>` | zmaže súbor alebo prázdny priečinok | áno |
| `put` / `get` | prenos súboru PC ↔ SD (cez klienta `put` / `get`, s kontrolou CRC) | put áno |
| `reboot` | reštart updatera | – |
| `scope` | spustí osciloskop | – |
| `upload bootloader\|updater\|scope\|cal\|tp [súbor] [-y] [whole]` | ako tlačidlo Upload | áno |
| `cfg show` | sektor 710: hex, platnosť, časovanie + predvoľba, zrkadlenie X / Y, hodnoty v použití | nie |
| `cfg get [súbor] [-y]` | sektor 710 do súboru (predvolene `TP_Screen.bin`, `-y` prepíše) | súbor |
| `cfg put [súbor] -y` | 512 B súbor do sektora 710 (bajt 0x1F zariadenia ostáva) | áno |
| `cfg byte <offset> <hodnota> -y` | jeden bajt sektora 710; pri 0x00..0x17 sa prepočíta checksum 0x18 | áno |
| `spi id` | identifikácia pôvodnej SPI flash FNIRSI | nie |
| `spi dump [súbor] [-y]` | celá flash 2× prečítaná do `backup/fnirsi_flash.bin` | súbor |
| `reserve` / `reserve extend [-y]` | stav / rozšírenie rezervy SD na 8 MB | áno (-y) |
| `tp test` | kontrola dotyku 5 bodmi | nie |
| `tp save -y` | zrkadlenie z `tp test` do sektora 710 (0x1C / 0x1D) | áno |
| `tp cfg [-y]` | konfigurácia GT911 len čítaním, záloha `backup/gt911_config.bin` | súbor |
| `lcd test` | testovací obrazec s aktuálnym časovaním | nie |
| `lcd preset [F\|1..5]` | zoznam / náhľad predvoľby časovania (60 s) | nie |
| `lcd edge l r t b` | posun obrazu podľa viditeľných rámčekov (náhľad 60 s) | nie |
| `lcd timing H V` | priame hodnoty časovania v hex (náhľad 60 s) | nie |
| `lcd save -y` | časovanie v použití do sektora 710 + checksum | áno |
| `lcd undo` | časovanie zo štartu, hlavná obrazovka | nie |
| `lcd off` | hlavná obrazovka, časovanie ostáva (v0.06l) | nie |
| `bat` | batéria v % a nabíjanie, či je zápis možný | nie |
| `ping` | `#PONG` – test spojenia | nie |
| `stat` | `#STAT ver= bat= chg= power= sd= free= term= rescue= disk= screen= lcd= rtc= fpga=` | nie |
| `time` / `time set YYYY-MM-DD hh:mm:ss` | hodiny DS3231 | time set áno |
| `opt` / `opt <kľúč> <hodnota> -y` | nastavenia updatera, uloží hneď | áno (-y) |

## 4. Keď niečo nejde

- **Záchranný terminál:** keď je terminál v Settings vypnutý, ale dotyk pri štarte neodpovedá alebo je sektor 710 neplatný,
  updater terminál aj tak zapne (`#READY … rescue`, v Settings žltý text). Vypnutie terminálu v Settings sa pýta (Confirm / Cancel).
- `#ERR battery low`: pripojiť nabíjačku alebo nabiť nad 50 %, potom zopakovať.

- `no answer` / timeout v klientovi: updater nebeží, zlý port (`ls /dev/ttyACM*`), alebo je prístroj v režime USB disku.
- Obraz po `lcd preset` zmizol: počkať 60 s (sám sa vráti), alebo `lcd undo`. Po `lcd save -y` so zlým časovaním:
  `cfg put -y` (predvolene `firmware Atlan & PECO/TP_Screen.bin` zo zálohy, bod 2.2), alebo `lcd preset 2` + `lcd save -y` naslepo cez konzolu.
- `#WARN sector not valid`: sektor 710 má zlý checksum alebo preambulu – bootloader použije predvolené hodnoty; opraví to
  `lcd save -y` (vytvorí sektor nanovo) alebo `cfg put` zo zálohy.
