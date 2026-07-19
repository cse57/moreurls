#!/bin/bash

# hakrawler.sh example.com output
domain=$1
output=$2

# FIX: use https:// so HTTPS-only targets are not missed
echo "https://$domain" | hakrawler -d 10 -insecure -t 10 -timeout 15 -u -subs 2>/dev/null | grep "$domain" | tee -a $output/hakrawler.txt
