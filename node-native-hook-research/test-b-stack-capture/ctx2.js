// ctx2.js
const a = require('./build/Release.addon.node');
const fs = require('fs');
const N = 200000;

// measures the average time per call
function bench(label, fn) {
    const t0 = process.hrtime.bigint();

    for (let i = 0; i < N; i++) fn();

    const t1 = process.hrtime.bigint();

    console.log(
        label.padEnd(8),
        (Number(t1 - t0) / N).toFixed(1),
        'ns/call'
    );
}

for (let round = 0; round < 3; round++) {
    bench('bare', () => a.bare()); // cost of a simple native addon call
    bench('ids1', () => a.captureIds1()); // cost of retrieving one stack frame numerically
    bench('ids3', () => a.captureIds3()); // cost of retrieving three stack frames numerically
    bench('str3', () => a.capture()); // cost of retrieving three stack frames and formatting their names
    bench('exists', () => fs.existsSync('/tmp')); // cost of the filesystem API call
}