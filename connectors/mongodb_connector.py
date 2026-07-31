"""
MongoDB source connector.

Pagination strategy: range-based on `_id` (or another indexed, sortable
field), never `skip()`. Large `skip()` values force MongoDB to walk and
discard every preceding document, which degrades badly on large
collections -- this connector does not implement skip-based pagination
at all, by design.

Documents are not assumed to be flat. Nested field extraction is
supported via dotted paths (e.g. "address.city"); arrays are returned
as-is and must be handled explicitly by the caller's field mapping --
this connector never silently flattens or drops nested structures.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from bson.objectid import ObjectId
from pymongo import MongoClient

from connectors.base_connector import SourceConnector
from utils.exceptions import ConnectionError as EtlConnectionError
from utils.exceptions import DataConversionError


def get_nested_value(document: Dict[str, Any], dotted_path: str) -> Any:
    """Extract a value from a document using a dotted path, e.g. 'a.b.c'.

    Returns None if any intermediate key is missing. Does not attempt to
    flatten arrays -- if a path segment resolves to a list, the list is
    returned as-is; further indexing into a list is not supported and
    raises DataConversionError so the failure is visible rather than
    silently returning None.
    """
    current: Any = document
    for segment in dotted_path.split("."):
        if isinstance(current, dict):
            current = current.get(segment)
        elif isinstance(current, list):
            raise DataConversionError(
                f"Field mapping path '{dotted_path}' passes through a list "
                f"at segment '{segment}', which is not supported. Map list "
                f"fields explicitly in your migration's field mapping."
            )
        else:
            return None
    return current


class MongoDBConnector(SourceConnector):
    """MongoDB connector used as a source."""

    def __init__(self, connection_config: Dict[str, Any], collection_name: str, logger: logging.Logger):
        self._config = connection_config
        self._collection_name = collection_name
        self._logger = logger
        self._client: Optional[MongoClient] = None
        self._collection = None

    def connect(self) -> None:
        try:
            self._client = MongoClient(
                self._config.get("uri"),
                connectTimeoutMS=self._config.get("connect_timeout_ms", 10000),
            )
            database = self._client[self._config.get("database")]
            self._collection = database[self._collection_name]
            self._logger.info(
                f"Connected to MongoDB database={self._config.get('database')} "
                f"collection={self._collection_name}"
            )
        except Exception as error:
            raise EtlConnectionError(f"Failed to connect to MongoDB: {error}") from error

    def close(self) -> None:
        try:
            if self._client:
                self._client.close()
                self._logger.info("MongoDB connection closed.")
        except Exception as error:
            self._logger.warning(f"Error while closing MongoDB connection: {error}")

    def fetch_batch(
        self,
        after_id: Optional[str] = None,
        limit: int = 10000,
        extra_filter: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Fetch up to `limit` documents ordered by `_id` ascending.

        If after_id is provided, only documents with _id greater than it
        are returned -- this is the range-based pagination cursor,
        equivalent in role to a MySQL primary-key checkpoint.
        """
        query: Dict[str, Any] = dict(extra_filter or {})
        if after_id:
            query["_id"] = {"$gt": ObjectId(after_id)}

        self._logger.info(f"[MONGODB_QUERY]: {query}")
        cursor = self._collection.find(query).sort("_id", 1).limit(limit)
        return list(cursor)

    def fetch_modified_since(
        self,
        modified_field: str,
        since,
        after_id: Optional[str] = None,
        limit: int = 10000,
    ) -> List[Dict[str, Any]]:
        """Fetch documents modified since `since`, paginated by `_id`."""
        query: Dict[str, Any] = {modified_field: {"$gte": since}}
        if after_id:
            query["_id"] = {"$gt": ObjectId(after_id)}

        self._logger.info(f"[MONGODB_SYNC_QUERY]: {query}")
        cursor = self._collection.find(query).sort("_id", 1).limit(limit)
        return list(cursor)

    def count_in_window(self, datetime_field: str, start, end) -> int:
        """Count documents where datetime_field is in [start, end)."""
        query = {datetime_field: {"$gte": start, "$lt": end}}
        return self._collection.count_documents(query)

    def fetch_ids_in_window(self, datetime_field: str, start, end) -> set:
        """Return the set of string _id values for documents in [start, end).

        Only the _id field is projected, keeping this memory-bounded even
        for a fairly large window.
        """
        query = {datetime_field: {"$gte": start, "$lt": end}}
        cursor = self._collection.find(query, projection={"_id": 1})
        return {str(doc["_id"]) for doc in cursor}

    def fetch_by_ids(self, id_values: List[str]) -> List[Dict[str, Any]]:
        """Fetch specific documents by their string _id values."""
        if not id_values:
            return []
        object_ids = [ObjectId(value) for value in id_values]
        cursor = self._collection.find({"_id": {"$in": object_ids}})
        return list(cursor)
