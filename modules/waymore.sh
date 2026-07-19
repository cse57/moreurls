#!/bin/bash

# waymore.sh example.com output
domain=$1
output=$2

# echo "[+] Running Waymore scan on [$domain]"
waymore -i $domain -mode U -c ~/tools/reconX/config/config/waymore_config.yml -oU $output/waymore.txt 2>/dev/null
