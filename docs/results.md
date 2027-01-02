# Witch Reader host results

> **Historical simulation · ed6210d.** The `risk` rows describe the old reader, not a failure prediction for #1547. See the X3 checks in [English](X3.md) or [繁體中文](X3.zh-TW.md).

Reader and SDK revisions ed6210d02dfc7c4432578fa1cf9b43859d939fb1, 69e151910218cd8b4a8bc7ecd7d1630e1d645792.

Single-family simulation with 3,014,656 bytes, zero reserved pages. Log size at 32 pages is zero for rejected families. Counts sum all physical faces. Routed and missing count repeated observations at 10, 12, 16 and 18 pt. The risk rows deliberately reproduce synthetic BoldItalic failures. See [method and configuration keys](../README.md#reader-integration).

| Family | Set | Bytes before → after | Glyphs before → after | Min pages | Log KiB at 32 after | Routed | New missing |
|---|---|---:|---:|---:|---:|---:|---:|
| GenKiMinEBGaramondTW | four | 61,164,908 → 31,755,736 | 148,676 → 81,620 | 40 → 28 | 512 | 152 | 0 |
| GenKiMinEBGaramondTW | three | 45,904,864 → 31,183,576 | 111,542 → 78,014 | 32 → 26 | 640 | 76 | 0 |
| GenKiMinEBGaramondTW | no-bold | 45,868,996 → 31,147,708 | 111,472 → 77,944 | 32 → 26 | 640 | 76 | 0 |
| GenKiMinEBGaramondTW | two | 30,608,952 → 30,609,048 | 74,338 → 74,338 | 24 → 24 | 768 | 0 | 0 |
| GenKiMinEBGaramondTW | risk | 30,608,952 → 15,887,612 | 74,338 → 40,810 | 24 → 18 | 1152 | 76 | 76 |
| GenKiMinEBGaramondTW | western | 61,164,908 → 31,258,320 | 148,676 → 79,112 | 40 → 27 | 576 | 152 | 0 |
| GenKiMinEBGaramondTC | four | 61,186,060 → 31,766,312 | 148,676 → 81,620 | 40 → 28 | 512 | 152 | 0 |
| GenKiMinEBGaramondTW-K10 | four | 62,302,736 → 32,831,108 | 148,676 → 81,324 | 40 → 28 | 512 | 152 | 0 |
| GenKiMinAlegreyaTW | four | 60,522,240 → 31,119,736 | 144,998 → 77,988 | 39 → 27 | 576 | 152 | 0 |
| GenKiMinAlegreyaTW | three | 45,405,820 → 30,687,852 | 108,749 → 75,244 | 31 → 25 | 704 | 76 | 0 |
| GenKiMinAlegreyaTW | no-bold | 45,406,444 → 30,688,476 | 108,748 → 75,243 | 31 → 25 | 704 | 76 | 0 |
| GenKiMinAlegreyaTW | two | 30,290,024 → 30,290,172 | 72,499 → 72,499 | 23 → 23 | 832 | 0 | 0 |
| GenKiMinAlegreyaTW | risk | 30,290,024 → 15,571,980 | 72,499 → 38,994 | 23 → 17 | 1216 | 76 | 76 |
| GenKiMinAlegreyaTW | western | 60,522,240 → 30,622,376 | 144,998 → 75,480 | 39 → 25 | 704 | 152 | 0 |
| GenKiMinAlegreyaTC | four | 60,543,376 → 31,130,304 | 144,998 → 77,988 | 40 → 28 | 512 | 152 | 0 |
| GenKiMinAlegreyaTW-K10 | four | 60,988,896 → 31,576,664 | 144,998 → 77,976 | 39 → 27 | 576 | 152 | 0 |
| cid | four | 53,704,580 → 27,467,860 | 150,736 → 79,334 | 40 → 26 | 640 | 152 | 0 |
| cid | three | 40,269,308 → 27,159,236 | 113,052 → 77,351 | 32 → 25 | 704 | 76 | 0 |
| cid | no-bold | 40,269,408 → 27,159,328 | 113,052 → 77,351 | 32 → 25 | 704 | 76 | 0 |
| cid | two | 26,834,136 → 26,834,384 | 75,368 → 75,368 | 24 → 24 | 768 | 0 | 0 |
| cid | risk | 26,834,136 → 13,723,940 | 75,368 → 39,667 | 24 → 17 | 1216 | 76 | 76 |
| cid | western | 53,704,580 → 27,086,760 | 150,736 → 76,930 | 40 → 26 | 640 | 152 | 0 |
| OpenDyslexic | four | 783,944 → 785,212 | 7,144 → 7,144 | 12 → 12 | 1408 | 0 | 0 |
