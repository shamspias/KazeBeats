"""
REST API endpoints for KazeBeats
Provides programmatic access to bot statistics and controls
"""

from aiohttp import web
import json
from datetime import datetime
from typing import Optional


class BotAPI:
    """API handler for bot endpoints"""

    def __init__(self, bot):
        self.bot = bot

    async def get_stats(self, request):
        """
        Get bot statistics
        GET /api/stats
        """
        try:
            stats = {
                "bot": {
                    "name": self.bot.config.BOT_NAME,
                    "version": self.bot.config.BOT_VERSION,
                    "uptime": str(datetime.utcnow() - self.bot.start_time),
                    "servers": len(self.bot.guilds),
                    "users": len(self.bot.users),
                    "commands_executed": self.bot.commands_executed,
                    "songs_played": self.bot.songs_played
                },
                "music": {
                    "active_players": len([vc for vc in self.bot.voice_clients if vc.is_playing()]),
                    "total_voice_connections": len(self.bot.voice_clients)
                },
                "cache": self.bot.cache.get_stats() if hasattr(self.bot, 'cache') else {},
                "timestamp": datetime.utcnow().isoformat()
            }

            return web.json_response(stats)

        except Exception as e:
            return web.json_response(
                {"error": str(e)},
                status=500
            )

    async def get_guilds(self, request):
        """
        Get list of guilds
        GET /api/guilds
        """
        try:
            guilds = [
                {
                    "id": str(guild.id),
                    "name": guild.name,
                    "member_count": guild.member_count,
                    "icon": str(guild.icon.url) if guild.icon else None,
                    "owner_id": str(guild.owner_id)
                }
                for guild in self.bot.guilds
            ]

            return web.json_response({
                "guilds": guilds,
                "total": len(guilds)
            })

        except Exception as e:
            return web.json_response(
                {"error": str(e)},
                status=500
            )

    async def get_guild_info(self, request):
        """
        Get specific guild information
        GET /api/guilds/{guild_id}
        """
        try:
            guild_id = int(request.match_info['guild_id'])
            guild = self.bot.get_guild(guild_id)

            if not guild:
                return web.json_response(
                    {"error": "Guild not found"},
                    status=404
                )

            # Get voice client if exists
            voice_client = guild.voice_client
            player_info = None

            if voice_client and hasattr(voice_client, 'current'):
                current = voice_client.current
                if current:
                    player_info = {
                        "playing": voice_client.is_playing(),
                        "paused": voice_client.is_paused(),
                        "track": {
                            "title": getattr(current, 'title', 'Unknown'),
                            "author": getattr(current, 'author', 'Unknown'),
                            "duration": getattr(current, 'length', 0) // 1000,
                            "url": getattr(current, 'uri', '')
                        }
                    }

            guild_info = {
                "id": str(guild.id),
                "name": guild.name,
                "member_count": guild.member_count,
                "icon": str(guild.icon.url) if guild.icon else None,
                "voice_channels": len(guild.voice_channels),
                "text_channels": len(guild.text_channels),
                "player": player_info
            }

            return web.json_response(guild_info)

        except ValueError:
            return web.json_response(
                {"error": "Invalid guild ID"},
                status=400
            )
        except Exception as e:
            return web.json_response(
                {"error": str(e)},
                status=500
            )

    async def get_queue(self, request):
        """
        Get queue for a guild
        GET /api/guilds/{guild_id}/queue
        """
        try:
            guild_id = int(request.match_info['guild_id'])
            guild = self.bot.get_guild(guild_id)

            if not guild:
                return web.json_response(
                    {"error": "Guild not found"},
                    status=404
                )

            voice_client = guild.voice_client
            if not voice_client or not hasattr(voice_client, 'queue'):
                return web.json_response({
                    "queue": [],
                    "total": 0
                })

            queue_items = []
            for track in voice_client.queue:
                queue_items.append({
                    "title": getattr(track, 'title', 'Unknown'),
                    "author": getattr(track, 'author', 'Unknown'),
                    "duration": getattr(track, 'length', 0) // 1000,
                    "url": getattr(track, 'uri', '')
                })

            return web.json_response({
                "queue": queue_items,
                "total": len(queue_items)
            })

        except ValueError:
            return web.json_response(
                {"error": "Invalid guild ID"},
                status=400
            )
        except Exception as e:
            return web.json_response(
                {"error": str(e)},
                status=500
            )

    async def health_check(self, request):
        """
        Health check endpoint
        GET /api/health
        """
        return web.json_response({
            "status": "healthy",
            "bot_ready": self.bot.is_ready(),
            "timestamp": datetime.utcnow().isoformat()
        })


def setup_api_routes(app, bot):
    """
    Setup API routes

    Args:
        app: aiohttp web application
        bot: Discord bot instance
    """
    api = BotAPI(bot)

    # Add routes
    app.router.add_get('/api/health', api.health_check)
    app.router.add_get('/api/stats', api.get_stats)
    app.router.add_get('/api/guilds', api.get_guilds)
    app.router.add_get('/api/guilds/{guild_id}', api.get_guild_info)
    app.router.add_get('/api/guilds/{guild_id}/queue', api.get_queue)

    return app
