# conn.gdb
set pagination off
set confirm off
break *0xb971a0
break *0xb971d0
ignore 1 1000000000
ignore 2 1000000000
run
info breakpoints
quit