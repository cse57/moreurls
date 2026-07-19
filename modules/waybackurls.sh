#!/bin/bash

# cariddi.sh example.com output
domain=$1
output=$2

echo $domain | waybackurls | egrep -v "^[[:blank:]]*$" | grep "$domain" | tee -a $output/waybackurls.txt