# probe.gdb
set pagination off
set confirm off
break node::fs::ExistsSync
ignore 1 1000000000
run
info breakpoints
quit