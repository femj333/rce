// ctx2.js
const a = require('./build/Release.addon.node');
const fs = require('fs');
const N = 200000;

function bench(label, fn) {
    const t0 = process.hrtime.bigint();
    console.log(label.padEnd(8), (Number(t1 - t0) / N).toFixed(1), 'ns/call');
}

for (let round = 0; round < 3; round++) {
    bench('bare', () => a.bare());
    bench('ids1', () => a.captureIds1());
    bench('ids3', () => a.captureIds3());
    bench('str3', () => a.capture());
    bench('exists', () => fs.existsSync('/tmp'));
}