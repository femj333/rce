import argparse
import pathlib
import sys
from api_to_syscalls.static_mapper import *
#from source_to_apis.binding_libs import *
from source_to_apis.get_APIs import extract_apis

'''
USAGE: python3 -ast <single json to analyze> -dir <dir to recursively analyze> - out <output file>

OUTPUT: apis.json, json of used apis

NOTE: must be run with "node_native_apis.txt" in working dir
'''

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Get the json file to analyze")

    parser.add_argument("-ast", "--ast", type=str, help="The name of the json file to analyze")
    parser.add_argument("-dir", "--directory", type=str, help="Directory to search for json files")
    parser.add_argument("-out", "--out", type=str, help="Output file")

    args = parser.parse_args()

    if args.ast is None and args.directory is None:
        print("ERROR: Missing arguments")
        print("Usage: python3 get_APIs.py -ast <ast json> -dir <directory to search>")
        exit()

    ext = args.ast.split('.')[1]
    if ext != "json":
        print("ERROR: json file required")
        exit(0)
    if args.out is not None:
        ext = args.out.split('.')[1]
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
    result = test(all_apis)
    json_file = args.out or "result.json"
    with open(os.path.join(os.path.dirname(__file__), json_file), "w") as f_w:
        json.dump(result, f_w)