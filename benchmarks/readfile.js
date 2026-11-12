
'use strict';

var fs = require('fs');
var path = require('path');

var file = process.argv[2] || __filename;
var iterations = Number(process.argv[3]) || 100;

var count = 0;
var start = Date.now();

function run() {
  if (count >= iterations) {
    console.log('Completed ' + count + ' reads');
    console.log('Elapsed: ' + (Date.now() - start) + ' ms');
    return;
  }

  fs.readFile(file, function (err, data) {
    if (err) {
      console.error(err.message);
      process.exitCode = 1;
      return;
    }

    // Consume the result so the read has a meaningful outcome.
    count++;
    run();
  });
}

run();
