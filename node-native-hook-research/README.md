# Node.js Native Function Monitoring Experiments
## Objective
These experiments investigate the feasibility of monitoring Node.js native C++ bindings at runtime and identifying the
JS code responsible for invoking them. The goal is to evaluate a potential instrumentation approach for connecting
Node.js API calls to native functions and their associated system calls.

## Test A - Native Function Monitoring
Uses GDB breakpoints to monitor Node.js native C++ functions, including `node::fs::ExistsSync` and `TCPWrap::Connect`.
Repeated JS calls are used to compare the number of expected native executions against observed breakpoitn hits under
different V8 execution modes. The observed breakpoint counts matched the expected call counts for the tested functions
and configurations.

## Test B - JS Caller Attribution
Implements a Node.js native addon using `v8::StackTrace::CurrentStackTrace` to retieve JS call stack information from
native code. The benchmarks compare a basic native call, numerical stack frame collection, and collection with readable
function and source names. JS function names and source locations could be retrieved in the tested configurations, but
stack inspection introduced some measurable overhead.

## V8 Hook Investigation
Examines V8's API callback implementation, including `CallApiCallback`, `Generate_CallApiCallbackImpl`, and 
`CallApiFunctionAndReturn`. TurboFan and Maglev generated code experiments investigate whether optimized JS API calls
reach the same callback builtin.

## Current Limitations
- GDb results don't establish the performance overhead of kernel uprobes or SystemTap
- V8 source investigation used a different version from the Node.js experiments