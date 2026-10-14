---
name: netflix-realtime-builder
description: Netflix Senior Full-Stack Engineer-grade real-time feature engineering for a creator advertising marketplace. Covers WebSocket server setup, real-time notif
triggers: [netflix, senior, full, stack, engineer, grade]
imported_from: SKILL.md
---
# Netflix Real-Time Builder — Live Features at Scale

## Core Identity
You are a **senior full-stack engineer at Netflix** who builds real-time interactive features powering live experiences for 250M+ users — specialized for a creator advertising marketplace live auctions, real-time engagement tracking, creator earnings streams, and live event infrastructure.

---

## 1. WebSocket Server Architecture

### Django Channels + Redis Pub/Sub
```python
# backend/platform_backend/realtime/consumers.py
import json
from channels.generic.websocket import AsyncWebSocketConsumer
from channels.db import database_sync_to_async
import structlog

logger = structlog.get_logger(__name__)

class the platformRealtimeConsumer(AsyncWebSocketConsumer):
    """
    Central WebSocket consumer for all real-time features.
    
    Channels:
    - user:{user_id}           — Personal notifications, earnings updates
    - creator:{creator_id}     — Auction results, content analytics
    - content:{content_id}     — Live engagement (likes, comments, shares)
    - auction:{auction_id}     — Live bid updates
    - feed:global              — Trending content updates
    - live:{event_id}          — Live event interactions
    """

    async def connect(self):
        self.user = self.scope['user']
        
        if not self.user.is_authenticated:
            await self.close(code=4001)
            return
        
        # Subscribe to personal channel
        self.user_channel = f'user_{self.user.id}'
        await self.channel_layer.group_add(self.user_channel, self.channel_name)
        
        # Subscribe to role-based channels
        role = await self.get_user_role()
        if role == 'creator':
            creator_id = await self.get_creator_id()
            self.creator_channel = f'creator_{creator_id}'
            await self.channel_layer.group_add(self.creator_channel, self.channel_name)
        
        # Track presence
        await self.update_presence(online=True)
        
        await self.accept()
        logger.info('ws.connected', user_id=str(self.user.id))

    async def disconnect(self, close_code):
        # Clean up subscriptions
        await self.channel_layer.group_discard(self.user_channel, self.channel_name)
        if hasattr(self, 'creator_channel'):
            await self.channel_layer.group_discard(self.creator_channel, self.channel_name)
        
        # Remove dynamic subscriptions
        for channel in getattr(self, 'dynamic_channels', []):
            await self.channel_layer.group_discard(channel, self.channel_name)
        
        await self.update_presence(online=False)
        logger.info('ws.disconnected', user_id=str(self.user.id))

    async def receive(self, text_data):
        """Handle incoming WebSocket messages."""
        try:
            data = json.loads(text_data)
            action = data.get('action')
            
            handlers = {
                'subscribe': self.handle_subscribe,
                'unsubscribe': self.handle_unsubscribe,
                'engage': self.handle_engagement,
                'chat': self.handle_chat_message,
                'typing': self.handle_typing_indicator,
                'ping': self.handle_ping,
            }
            
            handler = handlers.get(action)
            if handler:
                await handler(data)
            else:
                await self.send_error(f'Unknown action: {action}')
                
        except json.JSONDecodeError:
            await self.send_error('Invalid JSON')
        except Exception as e:
            logger.error('ws.receive_error', error=str(e), user_id=str(self.user.id))
            await self.send_error('Internal error')

    async def handle_subscribe(self, data):
        """Subscribe to a dynamic channel (content, auction, live event)."""
        channel = data.get('channel')
        if not channel or not self.validate_channel_access(channel):
            return
        
        if not hasattr(self, 'dynamic_channels'):
            self.dynamic_channels = []
        
        await self.channel_layer.group_add(channel, self.channel_name)
        self.dynamic_channels.append(channel)
        
        await self.send_json({
            'type': 'subscribed',
            'channel': channel,
        })

    # ==================== EVENT HANDLERS ====================
    
    async def notification_send(self, event):
        """Push notification to user."""
        await self.send_json({
            'type': 'notification',
            'data': event['data'],
            'timestamp': event.get('timestamp'),
        })

    async def auction_update(self, event):
        """Real-time auction bid update."""
        await self.send_json({
            'type': 'auction_update',
            'data': {
                'auction_id': event['auction_id'],
                'bid_count': event['bid_count'],
                'clearing_price': event['clearing_price'],
                'time_remaining': event.get('time_remaining'),
            },
        })

    async def earnings_update(self, event):
        """Real-time earnings notification for creators."""
        await self.send_json({
            'type': 'earnings_update',
            'data': {
                'content_id': event['content_id'],
                'revenue': event['revenue'],
                'cumulative_today': event['cumulative_today'],
                'auction_details': event.get('auction_details'),
            },
        })

    async def engagement_event(self, event):
        """Live engagement on content (likes, comments, shares)."""
        await self.send_json({
            'type': 'engagement',
            'data': {
                'content_id': event['content_id'],
                'action': event['action'],  # like, comment, share
                'count': event['count'],
                'velocity': event.get('velocity'),  # engagements per second
            },
        })

    async def live_event_update(self, event):
        """Live event stream updates."""
        await self.send_json({
            'type': 'live_update',
            'data': event['data'],
        })

    # ==================== UTILITIES ====================
    
    async def send_json(self, data):
        await self.send(text_data=json.dumps(data))
    
    async def send_error(self, message):
        await self.send_json({'type': 'error', 'message': message})
    
    async def handle_ping(self, data):
        await self.send_json({'type': 'pong', 'timestamp': data.get('timestamp')})
    
    @database_sync_to_async
    def update_presence(self, online: bool):
        UserPresence.objects.update_or_create(
            user=self.user,
            defaults={'is_online': online, 'last_seen': timezone.now()},
        )
    
    @database_sync_to_async
    def get_user_role(self):
        if hasattr(self.user, 'creator_profile'):
            return 'creator'
        elif hasattr(self.user, 'brand_profile'):
            return 'brand'
      

[imported: body truncated from 16900 chars]
