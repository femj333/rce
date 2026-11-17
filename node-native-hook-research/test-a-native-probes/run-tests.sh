#!/bin/bash

echo "Running test A: Native Function Monitoring"

echo "" > empty.js

count() { gdb -q -batch -x probe.gdb --args node "$@" 2>&1 | grep -i "already hit"; }

echo "baseline (script makes no calls):"; count empty.js
for f in "" "--jitless" "--always-sparkplug" "--no-opt"; do
  echo "== node $f =="; count $f hits.js
done