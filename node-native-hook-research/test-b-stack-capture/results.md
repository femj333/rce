# Test B: JS Caller Attribution and Overhead 

## Objective
Measure the overhead of capturing JS stack information from a C++ native addon

Compares:
- Capturing readable stack info (function names, script names, line nums)
- Capturing numerical stack info (script IDs, line nums, column nums)
- Capturing different numbers of stack frames
- The cost of a basic native functino call without stack inspection
- The cost of a real Node.js native operation (`fs.existsSync`)

## Environment
- OS: WSL2 Ubuntu 22.04
- Node.js: v26.13.1
- V8: 14.6.202.34-node.40

## Methodology
Two C++ native addon implementations were tested:

**addon.cc**
- `bare`: Empty native function used as a baseline
- `capture`; Captures up to 3 JS stack frames and formats them as readable strings containing function names, script 
names, and line numbers

**addon2.cc**
- `bare`: Empty native function used as a baseline
- `capture`; Captures up to 3 JS stack frames and formats them as readable strings containing function names, script 
names, and line numbers
- `captureIds1`: Captures numerical info for 1 stack frame (script ID, line number, column number)
- `captureIds3`: Captures numerical info for 3 stack frames
- `exists`: Measures the execution time of `fs.existsSync`

Each test was run under 4 Node.js execution configurations:
- Default
- `--jitless`
- `--no-opt`
- `--always-sparkplug`

Execution time was measured in nanoseconds per call

## Results

### addon.cc: Readable Stack Capture
| Execution Mode | Capture (ns/call) | Bare (ns/call) |
| --- | --- | --- |
| Default | 2,951.8 | 11.6 |
| JITless | 2,958.4 | 47.9 |
| Sparkplug | 3,037.8 | 8.6 |
| No optimization | 3,399.4 | 12.4 |

The captured stack consistently contained 3 frames:
```text
inner@ctx.js:2 < outer@ctx.js:3 < bench@ctx.js:7
```

### addon2.cc: Numeric and Readable Stack Capture
| Execution Mode | IDs 1 Frame (ns/call) | IDs 3 Frames (ns/call) | String 3 Frames (ns/call) | existsSync (ns/call) |
| --- | --- | --- |---|---|
| Default | 1,084.3 | 1,8621.1 | 2,935.4 | 677.8 |
| JITless | 720.6 | 1,628.0 | 2,748.2 | 1,454.3 |
| Sparkplug | 1,282.0 | 2,076.4 | 3,448.7 | 890.4 |
| No optimization | 1,117.0 | 2,252.9 | 3,603.9 | 721.5 |

## Conclusion
Capturing JS caller information from a native C++ addon introduces measurable overhead. The cost increases with the 
number of stack frames captured and is higher when converting stack information into readable strings. Capturing 
numerical identifiers instead of formatting function names and script locations is a potentially more efficient 
approach. The results suggest that numerical stack information could be collected during execution and resolved into
readable names afterward. Capturing caller information selectively for native operations may help with performance.

### Limitations
- the experiment captures synchronous JS stack frames. It doesn't establish attribution across asynchronous operations.



