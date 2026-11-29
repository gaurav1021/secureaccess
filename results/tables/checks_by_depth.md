# Median ALLOW check latency (ms) by path depth

Depth: oracle minimum number of tuple edges from the object to the user.

| scale | shape | depth | rebac_cte | rebac_closure | rbac |
|---|---|---|---|---|---|
| S | shallow_wide | 1 | 1.546 | 0.107 | 0.111 |
| S | shallow_wide | 2 | 1.589 | 0.109 | 0.109 |
| S | shallow_wide | 3 | 1.638 | 0.107 | 0.109 |
| S | shallow_wide | 4 | 1.869 | 0.109 | 0.109 |
| S | deep_narrow | 1 | 2.689 | 0.120 | 0.125 |
| S | deep_narrow | 2 | 2.894 | 0.120 | 0.127 |
| S | deep_narrow | 3 | 3.392 | 0.118 | 0.124 |
| S | deep_narrow | 4 | 2.964 | 0.123 | 0.124 |
| S | deep_narrow | 5 | 2.977 | 0.121 | 0.126 |
| S | deep_narrow | 6 | 3.206 | 0.120 | 0.125 |
| S | deep_narrow | 7 | 2.970 | 0.121 | 0.125 |
| S | deep_narrow | 8 | 3.090 | 0.120 | 0.124 |
| S | deep_narrow | 9 | 2.920 | 0.120 | 0.126 |
| S | deep_narrow | 10 | 3.024 | 0.121 | 0.125 |
| S | deep_narrow | 11 | 2.955 | 0.119 | 0.124 |
| S | deep_narrow | 12 | 3.259 | 0.119 | 0.123 |
| S | deep_narrow | 13 | 3.132 | 0.120 | 0.124 |
| S | cyclic | 1 | 14.8 | 0.250 | 0.259 |
| S | cyclic | 2 | 15.0 | 0.238 | 0.248 |
| S | cyclic | 3 | 15.3 | 0.243 | 0.263 |
| S | cyclic | 4 | 15.0 | 0.237 | 0.259 |
| S | cyclic | 5 | 14.9 | 0.253 | 0.263 |
| S | cyclic | 6 | 14.6 | 0.248 | 0.254 |
| S | cyclic | 7 | 14.5 | 0.244 | 0.259 |
| S | cyclic | 8 | 14.4 | 0.250 | 0.254 |
| S | cyclic | 9 | 14.3 | 0.253 | 0.252 |
| S | cyclic | 10 | 14.4 | 0.255 | 0.264 |
| S | cyclic | 11 | 14.0 | 0.246 | 0.271 |
| S | diamond_heavy | 1 | 2.810 | 0.165 | 0.153 |
| S | diamond_heavy | 2 | 2.853 | 0.165 | 0.155 |
| S | diamond_heavy | 3 | 3.051 | 0.160 | 0.152 |
| S | diamond_heavy | 4 | 2.950 | 0.160 | 0.154 |
| S | diamond_heavy | 5 | 2.832 | 0.161 | 0.156 |
| S | diamond_heavy | 6 | 2.820 | 0.160 | 0.151 |
| S | diamond_heavy | 7 | 2.647 | 0.166 | 0.158 |
| S | diamond_heavy | 8 | 2.778 | 0.183 | 0.159 |
| M | shallow_wide | 1 | 2.409 | 0.208 | 0.214 |
| M | shallow_wide | 2 | 2.332 | 0.199 | 0.207 |
| M | shallow_wide | 3 | 2.501 | 0.202 | 0.209 |
| M | shallow_wide | 4 | 2.791 | 0.207 | 0.212 |
| M | shallow_wide | 5 | 4.849 | 0.206 | 0.208 |
| M | deep_narrow | 1 | 4.255 | 0.235 | 0.247 |
| M | deep_narrow | 2 | 4.272 | 0.230 | 0.253 |
| M | deep_narrow | 3 | 4.541 | 0.230 | 0.259 |
| M | deep_narrow | 4 | 4.526 | 0.236 | 0.244 |
| M | deep_narrow | 5 | 4.931 | 0.234 | 0.247 |
| M | deep_narrow | 6 | 4.739 | 0.234 | 0.241 |
| M | deep_narrow | 7 | 4.860 | 0.230 | 0.250 |
| M | deep_narrow | 8 | 5.147 | 0.231 | 0.242 |
| M | deep_narrow | 9 | 5.402 | 0.241 | 0.254 |
| M | deep_narrow | 10 | 5.758 | 0.235 | 0.265 |
| M | deep_narrow | 11 | 5.586 | 0.233 | 0.255 |
| M | deep_narrow | 12 | 5.737 | 0.228 | 0.244 |
| M | deep_narrow | 13 | 5.786 | 0.235 | 0.251 |
| M | deep_narrow | 14 | 6.088 | 0.229 | 0.241 |
| M | deep_narrow | 15 | 6.185 | 0.231 | 0.250 |
| M | deep_narrow | 16 | 6.186 | 0.239 | 0.252 |
| M | deep_narrow | 17 | 6.212 | 0.224 | 0.246 |
| M | deep_narrow | 18 | 6.322 | 0.231 | 0.250 |
| M | deep_narrow | 19 | 6.311 | 0.238 | 0.258 |
| M | deep_narrow | 20 | 6.249 | 0.230 | 0.247 |
| M | cyclic | 1 | 119.8 | 0.243 | 0.259 |
| M | cyclic | 2 | 125.9 | 0.237 | 0.251 |
| M | cyclic | 3 | 124.2 | 0.241 | 0.255 |
| M | cyclic | 4 | 123.2 | 0.233 | 0.249 |
| M | cyclic | 5 | 122.3 | 0.241 | 0.253 |
| M | cyclic | 6 | 123.0 | 0.238 | 0.257 |
| M | cyclic | 7 | 122.8 | 0.241 | 0.256 |
| M | cyclic | 8 | 122.1 | 0.240 | 0.258 |
| M | cyclic | 9 | 119.7 | 0.243 | 0.259 |
| M | cyclic | 10 | 117.2 | 0.243 | 0.250 |
| M | cyclic | 11 | 113.5 | 0.237 | 0.255 |
| M | cyclic | 12 | 110.6 | 0.248 | 0.258 |
| M | cyclic | 13 | 108.2 | 0.245 | 0.256 |
| M | diamond_heavy | 1 | 2.906 | 0.195 | 0.198 |
| M | diamond_heavy | 2 | 2.894 | 0.188 | 0.186 |
| M | diamond_heavy | 3 | 3.006 | 0.190 | 0.179 |
| M | diamond_heavy | 4 | 3.102 | 0.192 | 0.188 |
| M | diamond_heavy | 5 | 3.229 | 0.198 | 0.195 |
| M | diamond_heavy | 6 | 3.461 | 0.189 | 0.194 |
| L | shallow_wide | 1 | 1.729 | 0.151 | 0.153 |
| L | shallow_wide | 2 | 1.792 | 0.153 | 0.150 |
| L | shallow_wide | 3 | 1.828 | 0.152 | 0.151 |
| L | shallow_wide | 4 | 1.863 | 0.149 | 0.151 |
| L | shallow_wide | 5 | 4.103 | 0.153 | 0.149 |
| L | deep_narrow | 1 | 4.431 | 0.249 | 0.259 |
| L | deep_narrow | 2 | 4.478 | 0.241 | 0.260 |
| L | deep_narrow | 3 | 5.088 | 0.236 | 0.277 |
| L | deep_narrow | 4 | 4.960 | 0.237 | 0.255 |
| L | deep_narrow | 5 | 5.040 | 0.244 | 0.249 |
| L | deep_narrow | 6 | 4.776 | 0.235 | 0.242 |
| L | deep_narrow | 7 | 5.362 | 0.236 | 0.262 |
| L | deep_narrow | 8 | 5.263 | 0.243 | 0.257 |
| L | deep_narrow | 9 | 5.566 | 0.240 | 0.256 |
| L | deep_narrow | 10 | 5.843 | 0.234 | 0.265 |
| L | deep_narrow | 11 | 5.900 | 0.249 | 0.245 |
| L | deep_narrow | 12 | 5.979 | 0.243 | 0.278 |
| L | deep_narrow | 13 | 5.972 | 0.237 | 0.251 |
| L | deep_narrow | 14 | 6.280 | 0.239 | 0.244 |
| L | deep_narrow | 15 | 6.400 | 0.234 | 0.254 |
| L | deep_narrow | 16 | 6.731 | 0.240 | 0.250 |
| L | deep_narrow | 17 | 7.604 | 0.242 | 0.273 |
| L | deep_narrow | 18 | 7.226 | 0.236 | 0.257 |
| L | deep_narrow | 19 | 7.112 | 0.228 | 0.249 |
| L | deep_narrow | 20 | 7.408 | 0.231 | 0.247 |
| L | deep_narrow | 21 | 8.232 | 0.227 | 0.249 |
| L | deep_narrow | 22 | 8.161 | 0.238 | 0.258 |
| L | deep_narrow | 23 | 7.787 | 0.238 | 0.263 |
| L | deep_narrow | 24 | 7.482 | 0.221 | 0.246 |
| L | deep_narrow | 25 | 9.643 | 0.230 | 0.261 |
| L | cyclic | 1 | 900.2 |  | 0.586 |
| L | cyclic | 2 | 1,074 |  | 0.604 |
| L | cyclic | 3 | 1,095 |  | 0.604 |
| L | cyclic | 4 | 1,100 |  | 0.571 |
| L | cyclic | 5 | 1,010 |  | 0.603 |
| L | cyclic | 6 | 1,091 |  | 0.600 |
| L | cyclic | 7 | 1,157 |  | 0.616 |
| L | cyclic | 8 | 1,162 |  | 0.579 |
| L | cyclic | 9 | 1,133 |  | 0.581 |
| L | cyclic | 10 | 1,146 |  | 0.583 |
| L | cyclic | 11 | 1,160 |  | 0.583 |
| L | cyclic | 12 | 1,168 |  | 0.587 |
| L | cyclic | 13 | 1,194 |  | 0.594 |
| L | cyclic | 14 | 1,147 |  | 0.581 |
| L | cyclic | 15 | 1,140 |  | 0.587 |
| L | cyclic | 16 | 1,110 |  | 0.603 |
| L | cyclic | 17 | 1,085 |  | 0.582 |
| L | cyclic | 18 | 1,033 |  | 0.585 |
| L | cyclic | 19 | 1,021 |  | 0.591 |
| L | cyclic | 20 | 976.1 |  | 0.560 |
| L | cyclic | 21 | 988.7 |  | 0.579 |
| L | cyclic | 22 | 934.1 |  | 0.572 |
| L | cyclic | 23 | 917.1 |  | 0.600 |
| L | cyclic | 24 | 898.4 |  | 0.567 |
| L | cyclic | 25 | 892.5 |  | 0.597 |
| L | cyclic | 26 | 848.8 |  | 0.548 |
| L | cyclic | 27 | 826.9 |  | 0.577 |
| L | cyclic | 28 | 825.9 |  | 0.589 |
| L | cyclic | 29 | 816.2 |  | 0.600 |
| L | cyclic | 30 | 794.3 |  | 0.576 |
| L | diamond_heavy | 1 | 5.060 | 0.267 | 0.276 |
| L | diamond_heavy | 2 | 4.860 | 0.274 | 0.284 |
| L | diamond_heavy | 3 | 5.525 | 0.274 | 0.275 |
| L | diamond_heavy | 4 | 5.337 | 0.268 | 0.280 |
| L | diamond_heavy | 5 | 5.512 | 0.271 | 0.284 |
| L | diamond_heavy | 6 | 5.923 | 0.273 | 0.281 |
| L | diamond_heavy | 7 | 6.708 | 0.279 | 0.282 |
| L | diamond_heavy | 8 | 19.2 | 0.272 | 0.279 |
| XL | shallow_wide | 1 | 1.419 | 0.123 | 0.141 |
| XL | shallow_wide | 2 | 1.422 | 0.125 | 0.139 |
| XL | shallow_wide | 3 | 1.455 | 0.125 | 0.139 |
| XL | shallow_wide | 4 | 1.488 | 0.126 | 0.141 |
| XL | shallow_wide | 5 | 2.612 | 0.124 | 0.134 |
| XL | deep_narrow | 1 | 3.593 |  | 0.234 |
| XL | deep_narrow | 2 | 2.381 |  | 0.175 |
| XL | deep_narrow | 3 | 3.050 |  | 0.174 |
| XL | deep_narrow | 4 | 3.190 |  | 0.190 |
| XL | deep_narrow | 5 | 5.150 |  | 0.245 |
| XL | deep_narrow | 6 | 5.312 |  | 0.233 |
| XL | deep_narrow | 7 | 3.182 |  | 0.184 |
| XL | deep_narrow | 8 | 3.465 |  | 0.178 |
| XL | deep_narrow | 9 | 3.803 |  | 0.168 |
| XL | deep_narrow | 10 | 3.344 |  | 0.185 |
| XL | deep_narrow | 11 | 2.783 |  | 0.149 |
| XL | deep_narrow | 12 | 4.142 |  | 0.177 |
| XL | deep_narrow | 13 | 6.305 |  | 0.235 |
| XL | deep_narrow | 14 | 4.432 |  | 0.187 |
| XL | deep_narrow | 15 | 4.037 |  | 0.165 |
| XL | deep_narrow | 16 | 4.740 |  | 0.192 |
| XL | deep_narrow | 17 | 3.867 |  | 0.178 |
| XL | deep_narrow | 18 | 6.458 |  | 0.180 |
| XL | deep_narrow | 19 | 3.605 |  | 0.163 |
| XL | deep_narrow | 20 | 4.583 |  | 0.216 |
| XL | deep_narrow | 21 | 3.905 |  | 0.163 |
| XL | deep_narrow | 22 | 5.756 |  | 0.211 |
| XL | cyclic | 1 | 3.808 |  |  |
| XL | cyclic | 2 | 2,701 |  |  |
| XL | cyclic | 3 | 6,871 |  |  |
| XL | cyclic | 4 | 4,978 |  |  |
| XL | cyclic | 5 | 8.490 |  |  |
| XL | cyclic | 6 | 7,036 |  |  |
| XL | cyclic | 7 | 6,515 |  |  |
| XL | cyclic | 8 | 4,393 |  |  |
| XL | cyclic | 9 | 6,837 |  |  |
| XL | cyclic | 10 | 6,909 |  |  |
| XL | cyclic | 11 | 6,524 |  |  |
| XL | cyclic | 12 | 6,275 |  |  |
| XL | cyclic | 13 | 7,676 |  |  |
| XL | cyclic | 14 | 7,433 |  |  |
| XL | cyclic | 15 | 7,665 |  |  |
| XL | cyclic | 16 | 5,958 |  |  |
| XL | cyclic | 17 | 5,487 |  |  |
| XL | cyclic | 18 | 6,778 |  |  |
| XL | cyclic | 19 | 4,096 |  |  |
| XL | cyclic | 20 | 5,797 |  |  |
| XL | cyclic | 21 | 8,043 |  |  |
| XL | cyclic | 22 | 7,054 |  |  |
| XL | cyclic | 23 | 6,379 |  |  |
| XL | cyclic | 24 | 8,025 |  |  |
| XL | cyclic | 25 | 6,744 |  |  |
| XL | cyclic | 26 | 5,804 |  |  |
| XL | cyclic | 27 | 7,417 |  |  |
| XL | cyclic | 28 | 4,554 |  |  |
| XL | cyclic | 29 | 7,299 |  |  |
| XL | cyclic | 30 | 5,304 |  |  |
| XL | cyclic | 31 | 7,958 |  |  |
| XL | cyclic | 32 | 7,689 |  |  |
| XL | diamond_heavy | 1 | 4.514 |  | 0.133 |
| XL | diamond_heavy | 2 | 5.217 |  | 0.146 |
| XL | diamond_heavy | 3 | 5.151 |  | 0.133 |
| XL | diamond_heavy | 4 | 4.400 |  | 0.132 |
| XL | diamond_heavy | 5 | 5.002 |  | 0.150 |
| XL | diamond_heavy | 6 | 6.307 |  | 0.108 |
| XL | diamond_heavy | 7 | 6.159 |  | 0.146 |
| XL | diamond_heavy | 8 | 25.6 |  | 0.136 |
| XL | diamond_heavy | 9 | 32.1 |  | 0.140 |
