#!/bin/bash

set -e

for source in addon.cc addon2.cc; do
  echo ""
  echo "======================="
  echo "Building $source"
  echo "======================="

  printf '{"targets":[{"target_name":"addon","sources":["%s"]}]}\n' "$source" > binding.gyp
  npx -y node-gyp rebuild

  if [ "$source" = "addon.cc" ]; then
    test_file="ctx.js"
  else
    test_file="ctx2.js"
  fi

  for f in "" "--jitless" "--no-opt" "--always-sparkplug"; do
    echo "== $source | node $f==";
    node $f "$test_file" | tail -4
  done
done

