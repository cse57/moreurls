#!/bin/bash

# spideyx.sh example.com output
domain=$1
output=$2

spideyx crawler -site http://$domain -dept 10 -ra -ar -mr -cs "$domain" -pl 10 -s -delay 0.5 -o $output/spideyx1.txt 2>/dev/null
spideyx crawler -site http://$domain -tgs 'a:href,link:src,src:script' -dept 10 -ra -ar -mr -cs "$domain" -pl 10 -s -delay 0.5 -o $output/spideyx2.txt 2>/dev/null
spideyx crawler -site http://$domain -tgs 'a:href,link:src,src:script' -dept 10 -ra -ar -mr -cs "$domain" -pl 10 -s -ps -delay 0.5 -o $output/spideyx3.txt 2>/dev/null
