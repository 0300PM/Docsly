from __future__ import annotations

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .models import ChatMessage, ChatThread


class PresenceConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self) -> None:
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return
        self.group = f"workspace-{user.id}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        await self.send_json({"type": "ready", "user": user.get_username()})

    async def disconnect(self, code: int) -> None:
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive_json(self, content: dict, **kwargs) -> None:
        action = content.get("action")
        if action == "ping":
            await self.send_json({"type": "pong"})
            return
        if action == "subscribe":
            thread_id = content.get("threadId")
            if not thread_id or not await self._owns_thread(thread_id):
                await self.send_json({"type": "error", "detail": "Brak dostępu do rozmowy."})
                return
            await self.channel_layer.group_add(f"thread-{thread_id}", self.channel_name)
            await self.send_json({"type": "subscribed", "threadId": thread_id})

    @database_sync_to_async
    def _owns_thread(self, thread_id: str) -> bool:
        user = self.scope["user"]
        return ChatThread.objects.filter(pk=thread_id, workspace__owner=user).exists()


class ThreadConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self) -> None:
        user = self.scope.get("user")
        thread_id = self.scope["url_route"]["kwargs"]["thread_id"]
        if not user or not user.is_authenticated or not await self._owns_thread(thread_id):
            await self.close(code=4403)
            return
        self.thread_id = thread_id
        self.group = f"thread-{thread_id}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        for message in await self._history(thread_id):
            await self.send_json({"type": "message", **message})

    async def disconnect(self, code: int) -> None:
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive_json(self, content: dict, **kwargs) -> None:
        prompt = (content.get("content") or "").strip()
        if not prompt:
            return
        message = await self._append(self.thread_id, "user", prompt)
        await self.channel_layer.group_send(self.group, {"type": "chat.message", "message": message})

    async def chat_message(self, event: dict) -> None:
        await self.send_json({"type": "message", **event["message"]})

    @database_sync_to_async
    def _owns_thread(self, thread_id: str) -> bool:
        return ChatThread.objects.filter(pk=thread_id, workspace__owner=self.scope["user"]).exists()

    @database_sync_to_async
    def _history(self, thread_id: str) -> list[dict]:
        return [
            {
                "id": str(message.id),
                "role": message.role,
                "content": message.content,
                "createdAt": message.created_at.isoformat(),
            }
            for message in ChatMessage.objects.filter(thread_id=thread_id)[:200]
        ]

    @database_sync_to_async
    def _append(self, thread_id: str, role: str, content: str) -> dict:
        message = ChatMessage.objects.create(thread_id=thread_id, role=role, content=content)
        ChatThread.objects.filter(pk=thread_id).update(updated_at=message.created_at)
        return {
            "id": str(message.id),
            "role": message.role,
            "content": message.content,
            "createdAt": message.created_at.isoformat(),
        }

