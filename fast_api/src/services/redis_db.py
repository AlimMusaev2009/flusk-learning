import redis


class RedisClient:
    def __init__(self):
        self.connect = redis.Redis(
            host="localhost",
            port=6379,
            db=0,
            decode_responses=True,
        )

    def get_redis_client(self):
        try:
            if self.connect.ping():
                print("REDIS Подключен")
            else:
                print("REDIS не Подключен")
        except redis.ConnectionError as e:
            print(f"REDIS не Подключен: {e}")
        return self.connect

    def get_redis_key(self, key):
        return self.connect.get(key)

    def set_redis_key(self, key, value):
        return self.connect.set(key, value)

    def delete_redis_key(self, key):
        return self.connect.delete(key)
