"""
Playlist cog for managing custom playlists
Create, manage, and play custom playlists with gaming-inspired UI
"""

import discord
from discord.ext import commands
from typing import Optional, List
import json

from bot.config import BotColors, BotEmojis
from core.search_engine import SearchEngine


class Playlist(commands.Cog):
    """Custom playlist management"""

    def __init__(self, bot):
        self.bot = bot
        self.emoji = BotEmojis()
        self.colors = BotColors()
        self.search_engine = SearchEngine(bot)

    @commands.hybrid_group(name="playlist", description="Playlist management commands")
    @commands.guild_only()
    async def playlist(self, ctx):
        """Playlist management commands"""
        if ctx.invoked_subcommand is None:
            await ctx.send_help(ctx.command)

    @playlist.command(name="create", description="Create a new playlist")
    async def playlist_create(self, ctx, name: str, *, description: Optional[str] = None):
        """
        Create a new playlist

        Args:
            name: Name of the playlist
            description: Optional description
        """
        # Validate name
        if len(name) > 32:
            embed = discord.Embed(
                title=f"{self.emoji.ERROR} Invalid Name",
                description="Playlist name must be 32 characters or less!",
                color=self.colors.ERROR_RED
            )
            return await ctx.send(embed=embed, delete_after=10)

        # Check if user has too many playlists
        user_playlists = await self.bot.db.get_user_playlists(ctx.author.id)
        if len(user_playlists) >= self.bot.config.MAX_PLAYLIST_SIZE:
            embed = discord.Embed(
                title=f"{self.emoji.ERROR} Playlist Limit Reached",
                description=f"You can only have up to {self.bot.config.MAX_PLAYLIST_SIZE} playlists!",
                color=self.colors.ERROR_RED
            )
            return await ctx.send(embed=embed, delete_after=10)

        # Create playlist
        try:
            playlist_id = await self.bot.db.create_playlist(
                ctx.author.id,
                ctx.guild.id,
                name,
                description
            )

            embed = discord.Embed(
                title=f"{self.emoji.SUCCESS} Playlist Created!",
                description=f"**{name}** has been created successfully!",
                color=self.colors.NEON_GREEN
            )

            embed.add_field(
                name="Playlist ID",
                value=f"`{playlist_id}`",
                inline=True
            )

            if description:
                embed.add_field(
                    name="Description",
                    value=description[:100],
                    inline=False
                )

            embed.add_field(
                name="Next Steps",
                value=(
                    f"• Add tracks: `!playlist add {playlist_id} <song>`\n"
                    f"• View playlist: `!playlist view {playlist_id}`\n"
                    f"• Play playlist: `!playlist play {playlist_id}`"
                ),
                inline=False
            )

            embed.set_footer(
                text=f"Created by {ctx.author}",
                icon_url=ctx.author.display_avatar.url
            )

            await ctx.send(embed=embed)

        except Exception as e:
            embed = discord.Embed(
                title=f"{self.emoji.ERROR} Creation Failed",
                description="Failed to create playlist. Please try again.",
                color=self.colors.ERROR_RED
            )
            await ctx.send(embed=embed, delete_after=10)

    @playlist.command(name="list", description="List your playlists")
    async def playlist_list(self, ctx):
        """List all playlists for the user"""
        playlists = await self.bot.db.get_user_playlists(ctx.author.id)

        if not playlists:
            embed = discord.Embed(
                title=f"{self.emoji.INFO} No Playlists Found",
                description=(
                    "You don't have any playlists yet!\n\n"
                    f"Create one with: `!playlist create <name>`"
                ),
                color=self.colors.INFO_BLUE
            )
            return await ctx.send(embed=embed)

        # Create playlist list embed
        embed = discord.Embed(
            title=f"{self.emoji.MUSIC} Your Playlists",
            description=f"You have **{len(playlists)}** playlist(s)",
            color=self.colors.NEON_PURPLE
        )

        for i, pl in enumerate(playlists[:10], 1):  # Show first 10
            tracks = json.loads(pl.get('tracks', '[]'))
            track_count = len(tracks)

            embed.add_field(
                name=f"{i}. {pl['name']}",
                value=(
                    f"ID: `{pl['id']}`\n"
                    f"Tracks: {track_count}\n"
                    f"Plays: {pl.get('plays', 0)}"
                ),
                inline=True
            )

        embed.set_footer(
            text=f"Requested by {ctx.author}",
            icon_url=ctx.author.display_avatar.url
        )

        await ctx.send(embed=embed)

    @playlist.command(name="add", description="Add a track to playlist")
    async def playlist_add(self, ctx, playlist_id: int, *, query: str):
        """
        Add track to playlist

        Args:
            playlist_id: ID of the playlist
            query: Song name or URL to add
        """
        # Get playlist to verify ownership
        user_playlists = await self.bot.db.get_user_playlists(ctx.author.id)
        playlist = next((p for p in user_playlists if p['id'] == playlist_id), None)

        if not playlist:
            embed = discord.Embed(
                title=f"{self.emoji.ERROR} Playlist Not Found",
                description="You don't own a playlist with that ID!",
                color=self.colors.ERROR_RED
            )
            return await ctx.send(embed=embed, delete_after=10)

        # Search for track
        embed = discord.Embed(
            title=f"{self.emoji.LOADING} Searching...",
            description=f"Looking for: **{query}**",
            color=self.colors.LOADING
        )
        msg = await ctx.send(embed=embed)

        try:
            # Use search engine to find track
            results = await self.search_engine.search_youtube(query, limit=1)

            if not results:
                embed = discord.Embed(
                    title=f"{self.emoji.ERROR} No Results",
                    description="Couldn't find that track. Try a different query.",
                    color=self.colors.ERROR_RED
                )
                return await msg.edit(embed=embed)

            track_data = results[0]

            # Add to playlist
            success = await self.bot.db.add_to_playlist(playlist_id, {
                "title": track_data.get('title', 'Unknown'),
                "url": track_data.get('url', ''),
                "author": track_data.get('author', 'Unknown'),
                "duration": track_data.get('duration', 0)
            })

            if success:
                embed = discord.Embed(
                    title=f"{self.emoji.SUCCESS} Track Added!",
                    description=f"Added to **{playlist['name']}**",
                    color=self.colors.NEON_GREEN
                )

                embed.add_field(
                    name="Track",
                    value=f"**{track_data.get('title', 'Unknown')}**",
                    inline=False
                )

                embed.add_field(
                    name="Author",
                    value=track_data.get('author', 'Unknown'),
                    inline=True
                )

                await msg.edit(embed=embed)
            else:
                embed = discord.Embed(
                    title=f"{self.emoji.ERROR} Failed to Add",
                    description="Couldn't add track to playlist.",
                    color=self.colors.ERROR_RED
                )
                await msg.edit(embed=embed)

        except Exception as e:
            embed = discord.Embed(
                title=f"{self.emoji.ERROR} Error",
                description="An error occurred while searching for the track.",
                color=self.colors.ERROR_RED
            )
            await msg.edit(embed=embed)

    @playlist.command(name="play", description="Play a playlist")
    async def playlist_play(self, ctx, playlist_id: int):
        """
        Play all tracks in a playlist

        Args:
            playlist_id: ID of the playlist to play
        """
        # Check if user is in voice channel
        if not ctx.author.voice:
            embed = discord.Embed(
                title=f"{self.emoji.ERROR} Not in Voice Channel",
                description="You need to be in a voice channel to play a playlist!",
                color=self.colors.ERROR_RED
            )
            return await ctx.send(embed=embed, delete_after=10)

        # Get playlist
        user_playlists = await self.bot.db.get_user_playlists(ctx.author.id)
        playlist = next((p for p in user_playlists if p['id'] == playlist_id), None)

        if not playlist:
            embed = discord.Embed(
                title=f"{self.emoji.ERROR} Playlist Not Found",
                description="Couldn't find that playlist!",
                color=self.colors.ERROR_RED
            )
            return await ctx.send(embed=embed, delete_after=10)

        tracks = json.loads(playlist.get('tracks', '[]'))

        if not tracks:
            embed = discord.Embed(
                title=f"{self.emoji.INFO} Empty Playlist",
                description=f"**{playlist['name']}** doesn't have any tracks yet!",
                color=self.colors.INFO_BLUE
            )
            return await ctx.send(embed=embed)

        # Delegate to music cog's play command
        music_cog = self.bot.get_cog('Music')
        if not music_cog:
            embed = discord.Embed(
                title=f"{self.emoji.ERROR} Music System Unavailable",
                description="The music system is currently unavailable.",
                color=self.colors.ERROR_RED
            )
            return await ctx.send(embed=embed)

        embed = discord.Embed(
            title=f"{self.emoji.LOADING} Loading Playlist...",
            description=f"**{playlist['name']}** ({len(tracks)} tracks)",
            color=self.colors.LOADING
        )
        await ctx.send(embed=embed)

        # Queue all tracks
        for track in tracks:
            try:
                await music_cog.play(ctx, query=track.get('url', track.get('title', '')))
            except Exception:
                continue

    @playlist.command(name="delete", description="Delete a playlist")
    async def playlist_delete(self, ctx, playlist_id: int):
        """
        Delete a playlist

        Args:
            playlist_id: ID of the playlist to delete
        """
        # This would require adding a delete method to DatabaseManager
        embed = discord.Embed(
            title=f"{self.emoji.WARNING} Feature Coming Soon",
            description="Playlist deletion will be available in a future update!",
            color=self.colors.WARNING_YELLOW
        )
        await ctx.send(embed=embed)


async def setup(bot):
    """Setup function for cog"""
    await bot.add_cog(Playlist(bot))
