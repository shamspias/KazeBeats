"""
Custom decorators for KazeBeats
DJ checks, voice channel validation, and more
"""

import discord
from discord.ext import commands
from typing import Callable
import functools


def is_dj():
    """
    Check if user has DJ role or is admin
    DJ role can be set per-guild in settings
    """
    async def predicate(ctx):
        if not ctx.guild:
            return False

        # Server owner and admins always have DJ permissions
        if ctx.author == ctx.guild.owner or ctx.author.guild_permissions.administrator:
            return True

        # Check for DJ role
        settings = await ctx.bot.db.get_guild_settings(ctx.guild.id)
        dj_role_id = settings.get('dj_role_id')

        if dj_role_id:
            dj_role = ctx.guild.get_role(dj_role_id)
            if dj_role in ctx.author.roles:
                return True

            # If DJ role is set but user doesn't have it, deny access
            raise commands.MissingRole(dj_role)

        # If no DJ role is set, allow everyone
        return True

    return commands.check(predicate)


def is_in_voice():
    """
    Check if user is in a voice channel
    """
    async def predicate(ctx):
        if not ctx.author.voice or not ctx.author.voice.channel:
            embed = discord.Embed(
                title="L Not in Voice Channel",
                description="You need to be in a voice channel to use this command!",
                color=0xFF0040
            )
            await ctx.send(embed=embed, delete_after=10)
            return False
        return True

    return commands.check(predicate)


def is_in_same_voice():
    """
    Check if user is in the same voice channel as the bot
    """
    async def predicate(ctx):
        if not ctx.author.voice or not ctx.author.voice.channel:
            embed = discord.Embed(
                title="L Not in Voice Channel",
                description="You need to be in a voice channel to use this command!",
                color=0xFF0040
            )
            await ctx.send(embed=embed, delete_after=10)
            return False

        if ctx.voice_client and ctx.voice_client.channel != ctx.author.voice.channel:
            embed = discord.Embed(
                title="L Different Voice Channel",
                description=f"You need to be in {ctx.voice_client.channel.mention} to use this command!",
                color=0xFF0040
            )
            await ctx.send(embed=embed, delete_after=10)
            return False

        return True

    return commands.check(predicate)


def is_player_playing():
    """
    Check if music player is currently playing
    """
    async def predicate(ctx):
        player = ctx.voice_client

        if not player:
            embed = discord.Embed(
                title="L Not Connected",
                description="I'm not connected to a voice channel!",
                color=0xFF0040
            )
            await ctx.send(embed=embed, delete_after=10)
            return False

        if not player.playing:
            embed = discord.Embed(
                title="L Nothing Playing",
                description="There's nothing playing right now!",
                color=0xFF0040
            )
            await ctx.send(embed=embed, delete_after=10)
            return False

        return True

    return commands.check(predicate)


def is_player_connected():
    """
    Check if bot is connected to a voice channel
    """
    async def predicate(ctx):
        if not ctx.voice_client:
            embed = discord.Embed(
                title="L Not Connected",
                description="I'm not connected to a voice channel!",
                color=0xFF0040
            )
            await ctx.send(embed=embed, delete_after=10)
            return False
        return True

    return commands.check(predicate)


def queue_not_empty():
    """
    Check if the queue has tracks
    """
    async def predicate(ctx):
        player = ctx.voice_client

        if not player:
            embed = discord.Embed(
                title="L Not Connected",
                description="I'm not connected to a voice channel!",
                color=0xFF0040
            )
            await ctx.send(embed=embed, delete_after=10)
            return False

        if not hasattr(player, 'queue') or player.queue.is_empty:
            embed = discord.Embed(
                title="L Empty Queue",
                description="The queue is empty!",
                color=0xFF0040
            )
            await ctx.send(embed=embed, delete_after=10)
            return False

        return True

    return commands.check(predicate)


def is_alone_with_bot():
    """
    Check if user is alone in voice channel with the bot
    Useful for skip voting
    """
    async def predicate(ctx):
        if not ctx.author.voice or not ctx.author.voice.channel:
            return False

        voice_channel = ctx.author.voice.channel

        # Count real members (exclude bots)
        real_members = [m for m in voice_channel.members if not m.bot]

        # User is alone with bot if they're the only real member
        return len(real_members) == 1

    return commands.check(predicate)


def feature_enabled(feature_name: str):
    """
    Check if a specific feature is enabled for the guild

    Args:
        feature_name: Name of the feature (e.g., 'effects', 'playlists', 'analytics')
    """
    async def predicate(ctx):
        if not ctx.guild:
            return True  # Allow in DMs by default

        enabled = await ctx.bot.db.get_guild_feature(ctx.guild.id, feature_name)

        if not enabled:
            embed = discord.Embed(
                title="L Feature Disabled",
                description=f"The **{feature_name}** feature is disabled on this server!",
                color=0xFF0040
            )
            await ctx.send(embed=embed, delete_after=10)
            return False

        return True

    return commands.check(predicate)


def vote_check():
    """
    Decorator for commands that require voting
    Automatically passes if user is DJ, admin, or alone with bot
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(self, ctx, *args, **kwargs):
            # Check if user is DJ or admin
            if ctx.author == ctx.guild.owner or ctx.author.guild_permissions.administrator:
                return await func(self, ctx, *args, **kwargs)

            # Check for DJ role
            settings = await ctx.bot.db.get_guild_settings(ctx.guild.id)
            dj_role_id = settings.get('dj_role_id')

            if dj_role_id:
                dj_role = ctx.guild.get_role(dj_role_id)
                if dj_role and dj_role in ctx.author.roles:
                    return await func(self, ctx, *args, **kwargs)

            # Check if alone with bot
            if ctx.author.voice and ctx.author.voice.channel:
                voice_channel = ctx.author.voice.channel
                real_members = [m for m in voice_channel.members if not m.bot]

                if len(real_members) == 1:
                    return await func(self, ctx, *args, **kwargs)

            # Require vote
            return await func(self, ctx, *args, **kwargs)

        return wrapper
    return decorator


def cooldown_with_message(rate: int, per: float, bucket: commands.BucketType):
    """
    Cooldown decorator that sends a user-friendly message

    Args:
        rate: Number of times command can be used
        per: Time period in seconds
        bucket: Cooldown bucket type
    """
    def decorator(func: Callable):
        # Apply the built-in cooldown decorator
        func = commands.cooldown(rate, per, bucket)(func)

        @functools.wraps(func)
        async def wrapper(self, ctx, *args, **kwargs):
            try:
                return await func(self, ctx, *args, **kwargs)
            except commands.CommandOnCooldown as e:
                embed = discord.Embed(
                    title="⏰ Command on Cooldown",
                    description=f"Please wait **{e.retry_after:.1f}s** before using this command again.",
                    color=0xFFD700
                )
                await ctx.send(embed=embed, delete_after=5)

        return wrapper
    return decorator


def require_premium():
    """
    Check if guild has premium features enabled
    (For future premium implementation)
    """
    async def predicate(ctx):
        # Placeholder for premium check
        # In production, this would check a database or external API
        embed = discord.Embed(
            title="=Q Premium Feature",
            description=(
                "This is a premium feature!\n\n"
                "To unlock premium features, visit our website or contact support."
            ),
            color=0xFFD700
        )
        await ctx.send(embed=embed)
        return False  # For now, always deny

    return commands.check(predicate)


async def can_modify_queue(ctx) -> bool:
    """
    Check if user can modify the queue
    Used for queue manipulation commands

    Returns:
        True if user has permission, False otherwise
    """
    # Admins and server owner can always modify
    if ctx.author == ctx.guild.owner or ctx.author.guild_permissions.administrator:
        return True

    # DJ role can modify
    settings = await ctx.bot.db.get_guild_settings(ctx.guild.id)
    dj_role_id = settings.get('dj_role_id')

    if dj_role_id:
        dj_role = ctx.guild.get_role(dj_role_id)
        if dj_role and dj_role in ctx.author.roles:
            return True

    # Users alone with bot can modify
    if ctx.author.voice and ctx.author.voice.channel:
        voice_channel = ctx.author.voice.channel
        real_members = [m for m in voice_channel.members if not m.bot]
        if len(real_members) == 1:
            return True

    return False
