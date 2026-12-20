# FNIRSI 1013D updater – console command guide (from v0.06m)

The console is the USB terminal of the updater (USB CDC, on Linux `/dev/ttyACM0`, on Windows a COM port). It can be used
with the PC client `pc_tools/updater_term.py` (needs `pip install pyserial`) or with any serial terminal (section 1.1).
The updater must be running and the device must be connected with a USB cable.

## 1. How to send commands

```bash
cd fnirsi_1013d_updater/pc_tools
python3 updater_term.py /dev/ttyACM0 cmd "<command>"                 # one command, prints the answer
python3 updater_term.py /dev/ttyACM0 put <file on the PC> "<SD path>"  # file from the PC to the SD card of the device
python3 updater_term.py /dev/ttyACM0 get "<SD path>" <file on the PC>  # file from the SD card to the PC
```

- Every answer ends with a line `#OK` or `#ERR`, then `#END`. The client returns exit code 0 (OK) or 2 (error).
- Other answer lines: `#WARN` warning, `#ASK` question on the device screen (answer by tapping, Cancel = `#ERR`),
  `#PROGRESS` progress, `#LCD`, `#TP`, `#CFG`, `#SPI` data.
- SD paths: `firmware Atlan & PECO/...`, separator `/` or `\`. Paths with spaces are fine inside the quoted command.
- **`-y`** = no question. Commands that write (upload, cfg put / byte, lcd save, tp save, reserve extend, opt) without `-y`
  only print what they would do, or ask on the screen. Always run them without `-y` first, read the `#WARN` lines, then with `-y`.
- The touch controller (GT911) and the original FNIRSI SPI flash are **never written**, only read.
- When the PC opens the port, the updater sends `#READY DSO1013D-updater v0.06m` (with `rescue` at the end when it switched the
  terminal on by itself, see section 4).
- Every command and its result is written to `BACKUP/console_log.txt` on the SD card (except `ping` and `stat`); above 64 KB it
  becomes `console_log.old`. View it with `cmd "cat BACKUP/console_log.txt"`.
- **A firmware write (upload, FPGA Upload) starts only with at least 50 % battery or with the charger connected**
  (otherwise `#ERR battery low`). If the battery drops during the write, the write goes on.

### 1.1 Without the script – any serial terminal

The console works without `updater_term.py` and without a PC application, in any serial terminal
(Linux `picocom`, `minicom`, `screen`; Windows PuTTY, Tera Term). Settings 115200 8N1 (the speed does not matter, it is USB),
line end CR or LF. Type the commands exactly as written after `cmd` below; each answer ends with `#OK` / `#ERR` and `#END`.

```bash
picocom -b 115200 --omap crlf --echo /dev/ttyACM0      # exit: Ctrl+A Ctrl+X
```
- All text commands work: `h`, `i`, `bat`, `stat`, `ls`, `cat`, `cfg show`, `lcd …`, `tp test`, `upload … -y`, `opt` …
- **`put` and `get` do not** – they move binary data in acknowledged blocks with a CRC; use `updater_term.py` (or the
  application) for them. A text file can be viewed with `cat`.
- If the terminal does not show what you type, switch on local echo (picocom `--echo`, PuTTY Local echo: Force on).

## 2. Recommended order

### 2.1 Always first – check the state

```bash
python3 updater_term.py /dev/ttyACM0 cmd "h"        # list of the commands of this updater version
python3 updater_term.py /dev/ttyACM0 cmd "i"        # versions: updater, FPGA, SD card, files on the SD and in the device
python3 updater_term.py /dev/ttyACM0 cmd "cfg show" # sector 710: display timing, touch mirroring, valid or not
python3 updater_term.py /dev/ttyACM0 cmd "bat"      # battery, whether a write is possible
python3 updater_term.py /dev/ttyACM0 cmd "stat"     # state in one line (for a PC application)
```

### 2.2 Backup before any write

```bash
python3 updater_term.py /dev/ttyACM0 cmd "cfg get -y"     # sector 710 -> firmware Atlan & PECO/TP_Screen.bin
python3 updater_term.py /dev/ttyACM0 get "firmware Atlan & PECO/TP_Screen.bin" TP_Screen.bin
python3 updater_term.py /dev/ttyACM0 cmd "spi id"         # is the original FNIRSI flash connected?
python3 updater_term.py /dev/ttyACM0 cmd "spi dump"       # whole flash read twice -> backup/fnirsi_flash.bin
python3 updater_term.py /dev/ttyACM0 cmd "tp cfg"         # GT911 configuration, read only -> backup/gt911_config.bin
```

### 2.3 Picture shifted or cut – centring the display

Test pattern: 7 frames 10 px apart from each edge (0 red, 10 orange, 20 yellow, 30 green, 40 cyan, 50 blue, 60 purple)
with numbers. **Right = the red frame 0 is fully visible on all four edges.**
While the pattern is shown, the clock and the battery are not drawn and touches are ignored (from v0.06l).

1. Look at the current state:
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd test"
   ```
2. Try the presets in the order **F, 2, 1, 3, 4, 5** (each one is shown at once, no restart):
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset"      # list of the presets and their values
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset F"    # F = timing found in the original FNIRSI flash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset 2"    # 1013D version 2 (standard)
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset 1"    # 1013D version 1
   python3 updater_term.py /dev/ttyACM0 cmd "lcd preset 3"    # 1013D version 3 (shifted)
   ```
   (4 = 1014D new, 5 = 1014D old.) **A preview that is not saved goes back after 60 s** (protection in case the picture
   is lost) – save it within 60 s.
3. When a preset fits, save it:
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd save -y"     # into sector 710 + checksum, used from the next start
   ```
4. Only when no preset fits – fine tuning. For each edge give the number of the first **fully** visible frame,
   in the order left, right, top, bottom:
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd edge 30 0 0 20"   # left only 30 fully visible, top 0, bottom only 20
   ```
   Repeat until all edges are 0. If the picture moves the wrong way, the next `lcd edge` turns the direction by itself
   (`direction turned`). Direct values (hex): `lcd timing 041E004A 041A0017`. Then `lcd save -y`.
5. Finish:
   ```bash
   python3 updater_term.py /dev/ttyACM0 cmd "lcd off"     # main screen, the timing in use stays (v0.06l)
   python3 updater_term.py /dev/ttyACM0 cmd "lcd undo"    # back to the timing of the start + main screen
   ```
6. `reboot` and `lcd test` again – check that the saved timing is used.

### 2.4 Touch is off (only after the display is centred)

```bash
python3 updater_term.py /dev/ttyACM0 cmd "tp test"     # tap the lit points 1..5 on the screen in order
```
- Points: 1 top left, 2 top right, 3 bottom right, 4 bottom left, 5 centre. Green mark = within 20 px, red = outside.
- At the end: deviation and the detected X / Y mirroring. 20 s without a touch = `#ERR timeout`; any key from the PC stops the test.
- When the test finds mirroring:
  ```bash
  python3 updater_term.py /dev/ttyACM0 cmd "tp save"     # prints what it would write
  python3 updater_term.py /dev/ttyACM0 cmd "tp save -y"  # 0x1C / 0x1D into sector 710 (backup, read back)
  python3 updater_term.py /dev/ttyACM0 cmd "reboot"
  python3 updater_term.py /dev/ttyACM0 cmd "tp test"     # check: touch OK
  ```

### 2.5 Writing firmware (e.g. when the touch does not work and Upload cannot be tapped)

```bash
python3 updater_term.py /dev/ttyACM0 put "scope v1.01m0.bin" "firmware Atlan & PECO/scope v1.01m0.bin"
python3 updater_term.py /dev/ttyACM0 cmd "crc firmware Atlan & PECO/scope v1.01m0.bin"   # CRC32 check
python3 updater_term.py /dev/ttyACM0 cmd "upload scope"       # question on the screen (#ASK)
python3 updater_term.py /dev/ttyACM0 cmd "upload scope -y"    # no question
python3 updater_term.py /dev/ttyACM0 cmd "scope"              # start the scope
```
- `upload bootloader | updater | scope | cal | tp [file] [-y] [whole]` – the same as the Upload button (backup, write,
  read back). Without a file the file chosen in the list is used, else the newest one. A name without a folder is taken
  from `firmware Atlan & PECO`. `cal` writes the input dividers only, `cal whole` the whole data.cal.
- FPGA Upload is on the screen only (it needs the hardware change of PC0..PC3).

### 2.6 SD card reserve (8 MB)

```bash
python3 updater_term.py /dev/ttyACM0 cmd "reserve"            # state: partition start, what would be kept / lost
python3 updater_term.py /dev/ttyACM0 cmd "reserve extend"     # warnings only (#WARN), does nothing
python3 updater_term.py /dev/ttyACM0 cmd "reserve extend -y"  # FORMATS the FAT! back up the card to the PC first, battery >= 50 %
```

### 2.7 Clock and updater settings

```bash
python3 updater_term.py /dev/ttyACM0 cmd "time"                          # #TIME 2026-12-20 10:30:00
python3 updater_term.py /dev/ttyACM0 cmd "time set $(date '+%Y-%m-%d %H:%M:%S')"   # clock from the PC
python3 updater_term.py /dev/ttyACM0 cmd "opt"                           # #OPT brightness=30 verify=1 ...
python3 updater_term.py /dev/ttyACM0 cmd "opt brightness 60 -y"          # changed and saved at once (sector 712)
python3 updater_term.py /dev/ttyACM0 cmd "opt usb_serial 0"              # warning only: no rescue from the PC without the terminal
```
`opt` keys: `brightness` 0..100, `verify`, `backup`, `confirm`, `exit`, `usb_serial` 0 / 1, `photo` 0 BMP / 1 PNG / 2 both.

## 3. All commands

| Command | Description | Writes? |
|---|---|---|
| `h` (`?`, `help`) | list of commands | no |
| `i` | info: updater, FPGA, SD card, battery, versions of the files on the SD and in the device | no |
| `p` | screen picture to `\picture\NNNN.bmp / .png` (format in Settings) | file on SD |
| `ls [folder]` | list: `D` date time name / `F` size date time name | no |
| `cat <file>` | show a file | no |
| `crc <file>` | `#CRC crc32 size` (zlib CRC32) | no |
| `rm <file>` | delete a file or an empty folder | yes |
| `put` / `get` | file transfer PC ↔ SD (client `put` / `get`, with CRC check) | put yes |
| `reboot` | restart the updater | – |
| `scope` | start the scope | – |
| `upload bootloader\|updater\|scope\|cal\|tp [file] [-y] [whole]` | as the Upload button | yes |
| `cfg show` | sector 710: hex, valid, timing + preset, X / Y mirroring, values in use | no |
| `cfg get [file] [-y]` | sector 710 into a file (default `TP_Screen.bin`, `-y` overwrites) | file |
| `cfg put [file] -y` | 512 B file into sector 710 (byte 0x1F of the device kept) | yes |
| `cfg byte <offset> <value> -y` | one byte of sector 710; for 0x00..0x17 the checksum 0x18 is updated | yes |
| `spi id` | identify the original FNIRSI SPI flash | no |
| `spi dump [file] [-y]` | whole flash read twice into `backup/fnirsi_flash.bin` | file |
| `reserve` / `reserve extend [-y]` | state / extension of the SD reserve to 8 MB | yes (-y) |
| `tp test` | touch check with 5 points | no |
| `tp save -y` | mirroring found by `tp test` into sector 710 (0x1C / 0x1D) | yes |
| `tp cfg [-y]` | GT911 configuration, read only, backup `backup/gt911_config.bin` | file |
| `lcd test` | test pattern with the timing in use | no |
| `lcd preset [F\|1..5]` | list / preview of a timing preset (60 s) | no |
| `lcd edge l r t b` | shift the picture by the visible frames (preview 60 s) | no |
| `lcd timing H V` | direct timing values in hex (preview 60 s) | no |
| `lcd save -y` | timing in use into sector 710 + checksum | yes |
| `lcd undo` | timing of the start, main screen | no |
| `lcd off` | main screen, the timing stays (v0.06l) | no |
| `bat` | battery % and charging, whether a write is possible | no |
| `ping` | `#PONG` – connection test | no |
| `stat` | `#STAT ver= bat= chg= power= sd= free= term= rescue= disk= screen= lcd= rtc= fpga=` | no |
| `time` / `time set YYYY-MM-DD hh:mm:ss` | DS3231 clock | time set yes |
| `opt` / `opt <key> <value> -y` | updater settings, saved at once | yes (-y) |

## 4. When something does not work

- **Rescue terminal:** when the terminal is off in Settings but the touch panel does not answer at the start or sector 710
  is not valid, the updater switches the terminal on anyway (`#READY … rescue`, yellow text in Settings). Switching the
  terminal off in Settings asks first (Confirm / Cancel).
- `#ERR battery low`: connect the charger or charge above 50 %, then try again.
- `no answer` / timeout in the client: the updater is not running, wrong port (`ls /dev/ttyACM*`), or the device is in USB disk mode.
- The picture is gone after `lcd preset`: wait 60 s (it comes back by itself), or `lcd undo`. After `lcd save -y` with a wrong
  timing: `cfg put -y` (default `firmware Atlan & PECO/TP_Screen.bin` from the backup, section 2.2), or `lcd preset 2` +
  `lcd save -y` blind from the console.
- `#WARN sector not valid`: sector 710 has a wrong checksum or preamble – the boot loader uses default values; fix it with
  `lcd save -y` (makes the sector new) or `cfg put` from the backup.
