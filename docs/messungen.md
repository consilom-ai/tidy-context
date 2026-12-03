# Measurements (short tests)

One line per test. Date 02.12.2026, tool version 0.1.1 (before the rename to tidy-context),
model claude-haiku-5-5 (thinking off). Test harness `s5-harness 0.1.0` unless stated. Tokens = input + cache
read + cache write; output apart. Delta = (B - A) / A. The test harness is not part of this
repository; the values are single measurements and cannot be re-run from it. The names of the tool, script and
handover command in these tests were replaced by the current names; no value was changed.

| Test | Tool / version | Runs | A | B | Delta | Task success A / B | Passed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M1 early handover, turns 13-20 incl. handover cost | harness | 2 | 227,841 / 221,799 | 238,707 / 281,337 | +4.8 % / +26.8 % (without handover cost -18.3 % / -15.0 %) | 5/5 / 5/5 | no |
| M2 handover file check | `tidy_context.py check` | 1 | - | 12 of 12 right | - | - | yes |
| M3 targeted reading | harness | 2 | 17,622 / 24,318 | 31,949 / 39,704 | +81.3 % / +63.3 %; tool characters -5.5 % / -39.7 % | 2/3, 3/3 / 3/3, 2/3 | no |
| M4 screenshots | harness, browser stand-in | 2 | 8,308 / 18,414 | 15,586 / 40,199 | +87.6 % / +118.3 %; images 0/0 and 2/3 | right / right | no |
| M5 progress file | harness, simulated compaction | 1 | 375,417 | 494,797 | +31.8 % | 10/10 / 10/10 | no |
| M6 script instead of model run, runs 2+3 | harness | 1 | 143,302 | 152,429 | +6.4 % | 3/3 x3 / 3/3 x3 | no |
| M7 model switch, turns 5-8 | harness, haiku-5-5 to haiku-4-5 | 1 | cache write 407 | cache write 6,940 | price-weighted +109.6 % | - | yes (rule shown) |
| M8 lean standing text (arithmetic example: doubling built in on purpose, measures deleting) | count_tokens + control call | 1 | 7,552 (doubled) | 878 (clean) | -88.4 % (calculation, not a habit result) | right / right | yes |
| M9a sub-agent package (sub-agent only; constructed contrast: whole history against a 296-character package) | harness | 1 | 136,469 (whole history) | 2,064 (package) | -98.5 % | 3/3 / 3/3 | yes (mechanics) |
| M9b sub-agent package, behaviour (main agent packs itself; B with the skill) | harness, `delegate_task` | 1 | 2,760 (without skill) | 12,744 (with skill) | +361.7 % (counter-finding; both packages about 400 characters) | 3/3 / 3/3 | no change in behaviour shown |
| M10 Hermes switches, neutral values | Hermes a428f5344f | 1 | 2,028,192 | 581,872 incl. compaction calls | -71.3 % (output +125 %, price-weighted -3.9 %) | 12/12 / 12/12 | yes, with reservation |
| M10 Hermes switches, key-like values | Hermes a428f5344f | 1 | 2,028,192 | 752,064 incl. compaction calls | -62.9 % (price-weighted +35.8 %) | 12/12 / 10 of 12 checks, recall 0 of 6 | no (masking) |
| M11 built-in compaction, turns 13-20 incl. compaction call | harness, simulated compaction | 2 | 227,841 / 221,799 | 174,003 / 147,779 | -23.6 % / -33.4 % | 5/5 / 5/5 | yes |

Price weighting (assumption, ratio of Anthropic list prices, no price stated): input 1, cache write 1.25, cache
read 0.1, output 5. Token use of all these tests together: 8,280,581 tokens (104,300 input, 1,658,028 cache write,
6,407,293 cache read, 110,960 output), plus 81,760 input tokens for Hermes compaction calls.
