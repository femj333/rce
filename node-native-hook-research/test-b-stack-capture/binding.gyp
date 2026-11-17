# binding.gyp and build
echo '{"targets":[{"target_name":"addon","sources":["addon.cc"]}]}' >
binding.gyp
npx -y node-gyp rebuild