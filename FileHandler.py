import os
import pandas as pd
import json

DATA_FOLDER = "Data"
FRIENDS_FOLDER = "Friends"

FRIEND_FOLDER_PATH = os.path.join(DATA_FOLDER, FRIENDS_FOLDER)

# def SaveDataFrame(Name, DataFrame : pd.DataFrame):
    
#     DataFrame.to_csv(Path)

def save_json(path, file_name, data_json):
    with open(os.path.join(path, file_name), "w") as file:
        json.dump(data_json, file)
        file.close()

def load_json(path, file_name):
    data = None

    try:
        with open(os.path.join(path, file_name), "r") as file:
            data = json.load(file)
            file.close()
    except FileNotFoundError:
        return None

    return data

def save_friend_list(id, list):
    file_name = f"{id}.json"
    
    data_json = {
        "friends": list
    }

    save_json(FRIEND_FOLDER_PATH, file_name, data_json)

def load_friends_list(Id) -> list[any] | None:
    file_name = f"{Id}.json"
    loaded_json = load_json(FRIEND_FOLDER_PATH, file_name)

    return loaded_json["friends"] if loaded_json is not None else None
