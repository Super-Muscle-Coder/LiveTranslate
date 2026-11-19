## after: scrollWidth / scrollHeight checks (70 screenshots)
- horizontal overflow or page scrollbar found in 0 of 70

## after: page background sampled from the real screenshots (9x9 mean, top margin above the content = light core; bottom right corner = darkest)
| screenshot | core px | core hex | corner hex | core/corner luminance | sidebar-title region is inside the lit area? |
|---|---|---|---|---|---|
| open_en_1366x768_z100.png | (341,14) | #304465 | #000000 | 57022.1x | page top at 25 % is lighter than the corner |
| open_en_1920x1080_z100.png | (480,14) | #304464 | #000000 | 56827.2x | page top at 25 % is lighter than the corner |
| open_vi_1366x768_z100.png | (341,14) | #304465 | #010101 | 187.9x | page top at 25 % is lighter than the corner |
| open_vi_1920x1080_z100.png | (480,14) | #304464 | #000000 | 56827.2x | page top at 25 % is lighter than the corner |

## after: contrast measured on the real app (page text on the sampled background; grain included)
| screenshot | point | bg | text | muted | dim | focus ring |
|---|---|---|---|---|---|---|
| open_en_1366x768_z100.png | light core (25 %, top margin) | #304465 | 8.54 | 5.10 | 3.51 | 6.78 |
| open_en_1366x768_z100.png | darkest (bottom right) | #000000 | 18.28 | 10.92 | 7.52 | 14.51 |
| open_en_1920x1080_z100.png | light core (25 %, top margin) | #304464 | 8.56 | 5.11 | 3.52 | 6.79 |
| open_en_1920x1080_z100.png | darkest (bottom right) | #000000 | 18.28 | 10.92 | 7.52 | 14.51 |
| open_vi_1366x768_z100.png | light core (25 %, top margin) | #304465 | 8.54 | 5.10 | 3.51 | 6.78 |
| open_vi_1366x768_z100.png | darkest (bottom right) | #010101 | 18.17 | 10.86 | 7.47 | 14.43 |
| open_vi_1920x1080_z100.png | light core (25 %, top margin) | #304464 | 8.56 | 5.11 | 3.52 | 6.79 |
| open_vi_1920x1080_z100.png | darkest (bottom right) | #000000 | 18.28 | 10.92 | 7.52 | 14.51 |
| settings_en_1366x768_z100.png | light core (25 %, top margin) | #304465 | 8.54 | 5.10 | 3.51 | 6.78 |
| settings_en_1366x768_z100.png | darkest (bottom right) | #000000 | 18.28 | 10.92 | 7.52 | 14.51 |
| settings_en_1920x1080_z100.png | light core (25 %, top margin) | #304464 | 8.56 | 5.11 | 3.52 | 6.79 |
| settings_en_1920x1080_z100.png | darkest (bottom right) | #010101 | 18.17 | 10.86 | 7.47 | 14.43 |
| settings_vi_1366x768_z100.png | light core (25 %, top margin) | #304465 | 8.54 | 5.10 | 3.51 | 6.78 |
| settings_vi_1366x768_z100.png | darkest (bottom right) | #010101 | 18.17 | 10.86 | 7.47 | 14.43 |
| settings_vi_1920x1080_z100.png | light core (25 %, top margin) | #304464 | 8.56 | 5.11 | 3.52 | 6.79 |
| settings_vi_1920x1080_z100.png | darkest (bottom right) | #010101 | 18.17 | 10.86 | 7.47 | 14.43 |

(text and muted need 4.5:1, focus ring 3:1, dim is not used on the page: 0 measured failures)