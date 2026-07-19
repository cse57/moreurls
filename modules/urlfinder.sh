#!/bin/bash

# urlfinder.sh example.com output
domain=$1
output=$2

urlfinder -duc -d $domain -all -pc ~/tools/reconX/config/config/urlfinder_config.yaml -silent -nc -timeout 10 -max-time 30 -o $output/urlfinder.txt
