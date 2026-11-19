## before: scrollWidth / scrollHeight checks (70 screenshots)
- horizontal overflow or page scrollbar found in 0 of 70

## before: page background sampled from the real screenshots (9x9 mean, top margin above the content = light core; bottom right corner = darkest)
| screenshot | core px | core hex | corner hex | core/corner luminance | sidebar-title region is inside the lit area? |
|---|---|---|---|---|---|
| open_en_1366x768_z100.png | (341,14) | #0f1115 | #0e1014 | 1.1x | page top at 25 % is NOT clearly lighter than the corner |
| open_en_1920x1080_z100.png | (480,14) | #0f1115 | #0e1014 | 1.1x | page top at 25 % is NOT clearly lighter than the corner |
| open_vi_1366x768_z100.png | (341,14) | #0f1115 | #0f1115 | 1.0x | page top at 25 % is NOT clearly lighter than the corner |
| open_vi_1920x1080_z100.png | (480,14) | #0f1115 | #0e1014 | 1.1x | page top at 25 % is NOT clearly lighter than the corner |

## before: contrast measured on the real app (page text on the sampled background; grain included)
| screenshot | point | bg | text | muted | dim | focus ring |
|---|---|---|---|---|---|---|
| open_en_1366x768_z100.png | light core (25 %, top margin) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| open_en_1366x768_z100.png | darkest (bottom right) | #0e1014 | 16.58 | 9.90 | 6.82 | 13.16 |
| open_en_1920x1080_z100.png | light core (25 %, top margin) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| open_en_1920x1080_z100.png | darkest (bottom right) | #0e1014 | 16.58 | 9.90 | 6.82 | 13.16 |
| open_vi_1366x768_z100.png | light core (25 %, top margin) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| open_vi_1366x768_z100.png | darkest (bottom right) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| open_vi_1920x1080_z100.png | light core (25 %, top margin) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| open_vi_1920x1080_z100.png | darkest (bottom right) | #0e1014 | 16.58 | 9.90 | 6.82 | 13.16 |
| settings_en_1366x768_z100.png | light core (25 %, top margin) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| settings_en_1366x768_z100.png | darkest (bottom right) | #0e1014 | 16.58 | 9.90 | 6.82 | 13.16 |
| settings_en_1920x1080_z100.png | light core (25 %, top margin) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| settings_en_1920x1080_z100.png | darkest (bottom right) | #0e1014 | 16.58 | 9.90 | 6.82 | 13.16 |
| settings_vi_1366x768_z100.png | light core (25 %, top margin) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| settings_vi_1366x768_z100.png | darkest (bottom right) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| settings_vi_1920x1080_z100.png | light core (25 %, top margin) | #0f1115 | 16.45 | 9.83 | 6.76 | 13.06 |
| settings_vi_1920x1080_z100.png | darkest (bottom right) | #0e1014 | 16.58 | 9.90 | 6.82 | 13.16 |

(text and muted need 4.5:1, focus ring 3:1, dim is not used on the page: 0 measured failures)