// ctx.js
const a = require('./build/Release/addon.node');

function inner() {
    a.capture();
}

function outer() {
    inner();
}

const N = 200000;

function bench(label, fn) {
    const t0 = process.hrtime.bigint();

    for (let i = 0; i < N; i++) fn();
    const t1 = process.hrtime.bigint();
    console.log(
        label.padEnd(8),
        (Number(t1-t0) / N).toFixed(1),
        'ns/call'
    );
}

for (let round = 0; round < 3; round++) {
    bench('bare', () => a.bare());
    bench('capture', outer);
}

console.log('last:', a.last());