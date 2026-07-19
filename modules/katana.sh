#!/bin/bash

# katana.sh example.com output
domain=$1
output=$2

# FIX: pass https://$domain so katana always has an explicit scheme
katana -u https://$domain -hl -sc -nos -noi -d 5 -jc -jsl -ct 20m -kf all -aff -fx -iqp -pc -dr -tlsi -time-stable 5 -c 60 -p 20 -rl 120 -silent -nc -duc -s breadth-first -ef 'css,aac,avi,cfg,cfm,csv,cur,doc,eot,egy,flv,gcn3,gif,ico,icon,jpeg,jpg,kml,lin,m4a,m4r,mdb,mp3,mp4,mpp,mpeg,mpg,otf,par,png,pro,rss,swf,swp,svg,tif,tiff,ttf,webm,webp,wma,wmv,woff,woff2,yao,yht,ogg' -o $output/katana1.txt

katana -u https://$domain -hl -sc -nos -noi -d 5 -jc -jsl -ct 20m -kf all -aff -fx -iqp -pc -dr -tlsi -time-stable 5 -c 60 -p 20 -rl 120 -silent -nc -duc -s depth-first -ef 'css,aac,avi,cfg,cfm,csv,cur,doc,eot,egy,flv,gcn3,gif,ico,icon,jpeg,jpg,kml,lin,m4a,m4r,mdb,mp3,mp4,mpp,mpeg,mpg,otf,par,png,pro,rss,swf,swp,svg,tif,tiff,ttf,webm,webp,wma,wmv,woff,woff2,yao,yht,ogg' -o $output/katana2.txt
