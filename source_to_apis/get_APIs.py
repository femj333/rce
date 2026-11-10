'''
USAGE: python3 -ast <single json to analyze> -dir <dir to recursively analyze>

OUTPUT: apis.json, json of used apis

NOTE: must be run with "node_native_apis.txt" in working dir
'''

import json
import argparse
import os
import pathlib

#should I just hardcode this list?
native_modules = []
BASE_DIR = pathlib.Path(__file__).resolve().parent
with open(BASE_DIR/"node_native_apis.txt", "r") as api_file:
    native_apis = api_file.read()
    native_modules = native_apis.split("\n")[:-1]

apis = []
def extract_apis(ast):

    if isinstance(ast, dict):
        for key, value in ast.items():
            if key == "callee":

                func = ""
                module = ""

                prop = value.get("property")
                if(prop is not None):
                    func = prop.get("name")

                obj = value.get("object")
                if(obj is not None):
                    module = obj.get("name")
                    


                node_api = f"{module}.{func}"

                if len(node_api) > 1: 
                    if f"{module}.js" in native_modules: 
                        apis.append(node_api) 

            extract_apis(value)

    elif isinstance(ast, list):
         for entry in ast:
              extract_apis(entry)

    return apis


parser = argparse.ArgumentParser(description="Get the json file to analyze")

parser.add_argument("-ast", "--ast", type=str, help="The name of the json file to analyze")
parser.add_argument("-dir","--directory", type=str, help="Directory to search for json files")

args = parser.parse_args()

if args.ast is None and args.directory is None:
    print("ERROR: Missing arguments")
    print("Usage: python3 get_APIs.py -ast <ast json> -dir <directory to search>")
    exit()


ext = args.ast.split('.')[1]
if ext != "json":
    print("ERROR: json file required")
    exit(0)

files = []

if args.ast is not None:
    if pathlib.Path(args.ast).is_file():
        
        files.append(args.ast)
    else:
        print(f"WARING: Could not find {args.ast}")

if args.directory is not None:
    dirpath = pathlib.Path(args.directory)
    if not dirpath.is_dir():
        print(f"Cannot find directory {args.directory}")
        exit()

    for dir in os.walk(dirpath):
        for file in dir[2]:
            if file.split(".")[1] == "json":
                files.append(pathlib.Path(dir[0], file))
        


all_apis = set()

for file in files:
    with open(file, "r") as current:
            ast = json.load(current)


    used_apis = extract_apis(ast)
    all_apis.update(used_apis)



json_dict = {"apis": used_apis} 

with open("apis.json", "w") as output:
     json.dump(json_dict, output)