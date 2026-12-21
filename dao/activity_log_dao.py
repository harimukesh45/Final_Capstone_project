import json
from datetime import datetime
from util.input_validator import date_range, number


class ActivityLogDAO:
    def __init__(self, database):
        self.logs = database["activity_log"]

    def deliver(self, cursor):
        cursor.execute("SELECT event_id,payload FROM pending_logs")
        for key, data in cursor.fetchall():
            event = json.loads(data)
            event["timestamp"] = datetime.fromisoformat(event["timestamp"])
            # Replaying after a network failure cannot duplicate an event.
            self.logs.update_one({"_id": key}, {"$setOnInsert": event}, upsert=True)
            cursor.execute("DELETE FROM pending_logs WHERE event_id=?", (key,))

    def search(self, record_id=None, dates=None):
        query = {}
        if record_id is not None:
            query["record_id"] = number(record_id)
        if dates:
            start, end = dates
            first, after = date_range(start, end)
            query["timestamp"] = {"$gte": first, "$lt": after}
        records = self.logs.find(query, {"_id": 0})
        return list(records.sort("timestamp", -1))

    def counts(self):
        # Count events by operation and give the result readable column names.
        group = {"$group": {"_id": "$operation", "count": {"$sum": 1}}}
        sort = {"$sort": {"_id": 1}}
        columns = {"$project": {"_id": 0, "operation": "$_id", "count": 1}}
        return list(self.logs.aggregate([group, sort, columns]))
