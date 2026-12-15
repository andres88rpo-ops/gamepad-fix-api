"""Conexión Singleton a MongoDB (pymongo en Atlas/local, mongomock en pruebas)."""
from functools import lru_cache
import settings


@lru_cache(maxsize=1)
def _client():
    uri = settings.mongo_uri()
    if uri.startswith("mongomock"):
        import mongomock

        return mongomock.MongoClient()
    from pymongo import MongoClient

    return MongoClient(uri, serverSelectionTimeoutMS=5000)


def get_db():
    return _client()[settings.mongo_db()]
