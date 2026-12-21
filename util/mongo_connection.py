from util.property_util import PropertyUtil


def get_database():
    from pymongo import MongoClient

    settings = PropertyUtil.read()["mongo"]
    return MongoClient(settings["uri"], serverSelectionTimeoutMS=1800, socketTimeoutMS=3000)[
        settings["database"]
    ]
