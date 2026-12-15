#!/bin/sh
# Builds skill/app/index.html from the page source and the reader it runs on the Mac.
cd "$(dirname "$0")/.."
sh src/check.sh || exit 1
python3 -c "s=open('src/index.src.html').read(); r=open('src/reader.py').read(); open('skill/app/index.html','w').write(s.replace('@@READER@@', r))"
echo "built skill/app/index.html"
