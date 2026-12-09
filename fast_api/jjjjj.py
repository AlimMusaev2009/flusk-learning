import redis

# Connect to Redis
r = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
    decode_responses=True
)

# Store and retrieve data
r.set("name", "Alia")
print("Stored:", r.get("name"))

# Update data
r.set("name", "Riya")
print("Updated:", r.get("name"))

# Store data with expiration
r.set("session:101", "active", ex=300)
print("Session:", r.get("session:101"))

# Delete data
r.delete("name")
print("After deletion:", r.get("name"))
