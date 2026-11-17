# Test A: Native Function Monitoring

## Objective
Determine whether a probe on a native C++ function observes every call from JS

## Environment
- OS: WSL2 Ubuntu 22.04
- Node.js: v26.13.1
- V8: 14.6.202.34-node.40

## Results
| Execution Mode | Expected Calls | Observed hits |
| --- | --- | --- |
| Default | 20,000 | 20,000 |
| JITless | 20,000 | 20,000 |
| Sparkplug | 20,000 | 20,000 |
| No optimization | 20,000 | 20,000 |

## Conclusion
The observed breakpoint counts matched the expected number of calls in all tested configurations


