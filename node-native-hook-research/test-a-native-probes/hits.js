// hit.js
const fs = require('fs');
function probe() {
    return fs.existsSync('/tmp');
}

for (let i = 0; i < 20000; i++) probe();