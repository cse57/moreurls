#!/bin/bash

# crawley.sh example.com output
domain=$1
output=$2

crawley -all -user-agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36" -subdomains -headless -depth 10 -silent -skip-ssl -workers 30 -timeout 15s -robots crawl https://$domain 2>/dev/null | grep "$domain" | tee -a $output/crawley1.txt
crawley -all -user-agent "Mozilla/5.0 (iPhone; CPU iPhone OS 8_3 like Mac OS X) AppleWebKit/600.1.4 (KHTML, like Gecko) Version/8.0 Mobile/12F70 Safari/600.1.4" -subdomains -headless -depth 10 -silent -skip-ssl -workers 30 -timeout 15s -robots crawl https://$domain 2>/dev/null | grep "$domain" | tee -a $output/crawley2.txt
