#!/bin/bash

# gau.sh example.com output
domain=$1
output=$2

echo $domain | gau --config ~/tools/reconX/config/config/gau_config.toml --timeout 10 2>/dev/null | grep "$domain" | tee -a $output/gau.txt
