import redis


class RedisClient:
    def __init__(self):
        self.connect = redis.Redis(
            host="localhost",
            port=6379,
            db=0,
            decode_responses=True,
        )

    def get_redis_client(self) -> bool:
        try:
            if self.connect.ping():
                print("REDIS Подключен")
                return True
            print("REDIS не Подключен")
            return False
        except redis.ConnectionError as e:
            print(f"REDIS не Подключен: {e}")
            return False

    def increment_counter(self, key: str) -> int:
        return int(self.connect.incr(key))

    def get_counter(self, key: str) -> int:
        value = self.connect.get(key)
        return int(value) if value is not None else 0

    def get_redis_key(self, key: str):
        return self.connect.get(key)

    def set_redis_key(self, key: str, value):
        return self.connect.set(key, value)

    def delete_redis_key(self, key: str):
        return self.connect.delete(key)
