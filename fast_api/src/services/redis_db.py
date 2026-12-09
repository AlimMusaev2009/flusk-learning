import redis

#Connect to redis
class RedisClient:
    def __init__(self):
        self.connect = redis.Redis(
            host="localhost",
            port=6379,
            db=0,
            decode_responses=True
        )

    def get_redis_client(self):
        if self.connect.ping():
            print("REDIS Подключен")
        else:
            print("REDIS не Подключен")

    def get_redis_key(self, key):
        return self.connect.get(key)

    def set_redis_key(self, key, value):
        self.connect.set(key, value)

    def delete_redis_key(self, key):
        self.connect.delete(key)