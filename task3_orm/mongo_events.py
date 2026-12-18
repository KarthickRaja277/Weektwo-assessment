"""Store 5 order events in MongoDB (pymongo) and aggregate totals per customer with $group.

Run:  python mongo_events.py
Env:  MONGO_URI (default mongodb://localhost:27017). Set MONGO_URI=mock to use mongomock (no server needed).
"""
import os

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

if MONGO_URI == "mock":
    import mongomock
    client = mongomock.MongoClient()
else:
    from pymongo import MongoClient
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)

events = client["retail"]["order_events"]

EVENTS = [
    {"event": "order_placed", "customer_id": 1, "amount": 700},
    {"event": "order_placed", "customer_id": 1, "amount": 600},
    {"event": "order_placed", "customer_id": 2, "amount": 300},
    {"event": "order_placed", "customer_id": 2, "amount": 900},
    {"event": "order_placed", "customer_id": 3, "amount": 450},
]

if __name__ == "__main__":
    events.delete_many({})
    events.insert_many(EVENTS)
    print("Inserted", events.count_documents({}), "events")

    pipeline = [
        {"$group": {"_id": "$customer_id", "total": {"$sum": "$amount"}, "orders": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
    ]
    for row in events.aggregate(pipeline):
        print(f"Mongo totals: customer {row['_id']} -> {row['total']} ({row['orders']} events)")
