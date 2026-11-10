//npm install esgraph esprima

const parse = require("esprima");
const fs = require("fs")

const filename = process.argv[2]

var code

//read source code
try{
     code = fs.readFileSync(filename, "utf8")
}
catch (err){
    console.error("Error reading code file: ", err)
}

//parse into ast
const ast = parse.parseScript(code, {
    range: true,
    loc: true,
});

//format as json and write to file
const ast_json = JSON.stringify(ast, null, 2)
fs.writeFileSync("ast.json", ast_json)

console.log("AST saved to ast.json")


