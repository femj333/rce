from pathlib import *

files = set()

with open("all_apis.txt", "r") as file:
    for line in file:
        filename = line.split(":")[0]

        file_path = Path(filename)

        nodeAPI = file_path.parts[-1]
    
        files.add(nodeAPI)
        print(f'Attempted to add {filename}')

    print(len(files))

with open("node_native_apis.txt",  "w") as output:
    for filename in files:
        output.write(filename+"\n")