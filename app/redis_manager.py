import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import redis.asyncio as redis
from redis.exceptions import RedisError
from app.config import settings

class RedisManager:
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.pubsub: Optional[redis.PubSub] = None
        self._recent_messages: Dict[str, List[Dict[str, Any]]] = {}
        self._online_users: Dict[str, Dict[str, float]] = {}
        self._rate_limits: Dict[str, int] = {}

    async def init_redis(self) -> None:
        try:
            self.redis_client = redis.Redis.from_url(
                settings.REDIS_URL,
                password=settings.REDIS_PASSWORD or None,
                decode_responses=True,
                encoding="utf-8",
                socket_connect_timeout=2
            )
            await self.redis_client.ping()
            print("✅ Redis conectado com sucesso!")
        except RedisError as e:
            print(f"⚠️  Redis não disponível. Usando cache em memória.")
            self.redis_client = None

    async def close_redis(self) -> None:
        if self.redis_client:
            await self.redis_client.close()

    async def add_recent_message(self, room: str, message: Dict[str, Any]) -> None:
        if self.redis_client:
            try:
                key = f"chat:{room}:recent"
                message_json = json.dumps(message, ensure_ascii=False)
                async with self.redis_client.pipeline() as pipe:
                    await pipe.lpush(key, message_json)
                    await pipe.ltrim(key, 0, settings.RECENT_MESSAGES_LIMIT - 1)
                    await pipe.expire(key, 3600)
                    await pipe.execute()
            except RedisError:
                pass
        else:
            # Cache em memória
            if room not in self._recent_messages:
                self._recent_messages[room] = []
            self._recent_messages[room].insert(0, message)
            # Mantém apenas as últimas 50 mensagens
            if len(self._recent_messages[room]) > settings.RECENT_MESSAGES_LIMIT:
                self._recent_messages[room] = self._recent_messages[room][:settings.RECENT_MESSAGES_LIMIT]

    async def get_recent_messages(self, room: str) -> List[Dict[str, Any]]:
        if self.redis_client:
            try:
                key = f"chat:{room}:recent"
                messages_json = await self.redis_client.lrange(key, 0, -1)
                messages = []
                for msg_json in messages_json:
                    try:
                        message_data = json.loads(msg_json)
                        messages.append(message_data)
                    except json.JSONDecodeError:
                        continue
                return list(reversed(messages))
            except RedisError:
                return []
        else:
            # Cache em memória
            return list(reversed(self._recent_messages.get(room, [])))

    async def set_user_online(self, room: str, username: str) -> None:
        if self.redis_client:
            try:
                key = f"chat:{room}:online_users"
                await self.redis_client.zadd(key, {username: datetime.now(timezone.utc).timestamp()})
                await self.redis_client.expire(key, settings.ONLINE_USERS_TTL)
            except RedisError:
                pass
        else:
            # Cache em memória
            if room not in self._online_users:
                self._online_users[room] = {}
            self._online_users[room][username] = datetime.now(timezone.utc).timestamp()

    async def get_online_users(self, room: str) -> List[str]:
        if self.redis_client:
            try:
                key = f"chat:{room}:online_users"
                min_score = datetime.now(timezone.utc).timestamp() - settings.ONLINE_USERS_TTL
                await self.redis_client.zremrangebyscore(key, 0, min_score)
                users = await self.redis_client.zrange(key, 0, -1)
                return users
            except RedisError:
                return []
        else:
            # Cache em memória
            current_time = datetime.now(timezone.utc).timestamp()
            min_time = current_time - settings.ONLINE_USERS_TTL
            
            if room in self._online_users:
                # Remove usuários inativos
                self._online_users[room] = {
                    user: timestamp 
                    for user, timestamp in self._online_users[room].items() 
                    if timestamp > min_time
                }
                return list(self._online_users[room].keys())
            return []

    async def check_rate_limit(self, identifier: str) -> bool:
        if self.redis_client:
            try:
                key = f"rate_limit:{identifier}"
                current = await self.redis_client.get(key)
                if current is None:
                    await self.redis_client.setex(
                        key, 
                        settings.RATE_LIMIT_WINDOW, 
                        settings.RATE_LIMIT_MAX_REQUESTS - 1
                    )
                    return True
                elif int(current) > 0:
                    await self.redis_client.decr(key)
                    return True
                else:
                    return False
            except RedisError:
                return True
        else:
            # Rate limit em memória
            key = f"rate_limit:{identifier}"
            if key not in self._rate_limits:
                self._rate_limits[key] = settings.RATE_LIMIT_MAX_REQUESTS - 1
                return True
            elif self._rate_limits[key] > 0:
                self._rate_limits[key] -= 1
                return True
            else:
                return False

    async def publish_message(self, room: str, message: Dict[str, Any]) -> None:
        if self.redis_client:
            try:
                channel = f"chat:{room}"
                message_json = json.dumps(message, ensure_ascii=False)
                await self.redis_client.publish(channel, message_json)
            except RedisError:
                pass
        # Para cache em memória, o broadcast é feito via WebSocketManager

redis_manager = RedisManager()