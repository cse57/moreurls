#!/bin/bash

# gospider.sh example.com output
domain=$1
output=$2

gospider -s https://$domain -u "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36" --blacklist ".(css|jpg|jpeg|png|svg|img|gif|mp4|flv|ogv|webm|webp|mov|mp3|m4a|m4p|scss|tif|tiff|ttf|otf|woff|woff2|bmp|ico|icon|eot|htc|rtf|swf|image|js)" --quiet -d 10 -c 10 -t 10 --raw --sitemap --js --include-other-source --timeout 15 -k 2 -K 3 -a --subs --whitelist-domain "'\b(https?|http)://$domain" -o $output/gospider1.txt
gospider -s https://$domain -u "Mozilla/5.0 (iPhone; CPU iPhone OS 8_3 like Mac OS X) AppleWebKit/600.1.4 (KHTML, like Gecko) Version/8.0 Mobile/12F70 Safari/600.1.4" --blacklist ".(css|jpg|jpeg|png|svg|img|gif|mp4|flv|ogv|webm|webp|mov|mp3|m4a|m4p|scss|tif|tiff|ttf|otf|woff|woff2|bmp|ico|icon|eot|htc|rtf|swf|image|js)" --quiet -d 10 -c 10 -t 10 --raw --sitemap --js --include-other-source --timeout 15 -k 2 -K 3 -a --subs --whitelist-domain "'\b(https?|http)://$domain" -o $output/gospider2.txt
