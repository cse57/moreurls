#!/bin/bash

# gau.sh example.com output
domain=$1
output=$2

crawlergo -c /usr/bin/google-chrome --max-crawled-count 2000 --max-tab-count 10 --tab-run-timeout 30s --wait-dom-content-loaded-timeout 30s --fuzz-path --robots-path --ignore-url-keywords image --log-level info --output-mode raw --output-raw $output/crawlergo.txt https://$domain >/dev/null 2>&1
