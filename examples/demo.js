const fs = require("fs");

function processFile(shouldRead) {
    if (shouldRead) {
        fs.readFileSync("input.txt");
    } else {
        fs.writeFileSync("output.txt", "Hello!");
    }

    console.log("Finished");
}

processFile(true);
