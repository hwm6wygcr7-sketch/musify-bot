import discord
from discord.ext import commands
import wavelink
import asyncio

from config import TOKEN, LAVALINK_URI, LAVALINK_PASSWORD

# =========================
# BOT SETUP
# =========================
intents = discord.Intents.default()
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents)

queues = {}
loop_mode = {}

# =========================
# READY EVENT
# =========================
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

    node = wavelink.Node(
        uri=LAVALINK_URI,
        password=LAVALINK_PASSWORD
    )

    await wavelink.Pool.connect(client=bot, nodes=[node])
    await bot.tree.sync()

    print("🎧 Music bot online (clean version)")

# =========================
# SMART SEARCH
# =========================
async def smart_search(query: str):
    try:
        return await wavelink.Playable.search(query)
    except:
        try:
            return await wavelink.Playable.search(f"scsearch:{query}")
        except:
            return []

# =========================
# PLAY COMMAND
# =========================
@bot.tree.command(name="play")
async def play(interaction: discord.Interaction, query: str):

    await interaction.response.defer()

    if not interaction.user.voice:
        return await interaction.followup.send("Join a voice channel first.")

    if not interaction.guild.voice_client:
        await interaction.user.voice.channel.connect(cls=wavelink.Player)

    player: wavelink.Player = interaction.guild.voice_client
    gid = interaction.guild.id

    queues.setdefault(gid, [])

    results = await smart_search(query)

    if not results:
        return await interaction.followup.send("No results found.")

    track = results[0]

    if player.playing:
        queues[gid].append(track)
        return await interaction.followup.send(f"Queued: {track.title}")

    await player.play(track)

    await interaction.followup.send(f"Now playing: {track.title}")

# =========================
# LOOP COMMAND
# =========================
@bot.tree.command(name="loop")
async def loop(interaction: discord.Interaction, mode: str):

    mode = mode.lower()

    if mode not in ["off", "track", "queue"]:
        return await interaction.response.send_message("Use: off, track, queue", ephemeral=True)

    loop_mode[interaction.guild.id] = mode

    await interaction.response.send_message(f"Loop set to {mode}", ephemeral=True)

# =========================
# TRACK END HANDLER
# =========================
@bot.event
async def on_wavelink_track_end(payload):

    player = getattr(payload, "player", None)
    if not player:
        return

    guild = getattr(player, "guild", None)
    if not guild:
        return

    gid = guild.id
    mode = loop_mode.get(gid, "off")
    track = getattr(payload, "track", None)

    # LOOP TRACK
    if mode == "track" and track:
        await asyncio.sleep(1)
        await player.play(track)
        return

    # LOOP QUEUE
    if mode == "queue" and gid in queues and queues[gid]:
        t = queues[gid].pop(0)
        queues[gid].append(t)
        await asyncio.sleep(1)
        await player.play(t)
        return

    # NORMAL QUEUE
    if gid in queues and queues[gid]:
        await asyncio.sleep(1)
        await player.play(queues[gid].pop(0))

# =========================
# SKIP
# =========================
@bot.tree.command(name="skip")
async def skip(interaction: discord.Interaction):

    if interaction.guild.voice_client:
        await interaction.guild.voice_client.stop()

    await interaction.response.send_message("Skipped", ephemeral=True)

# =========================
# STOP
# =========================
@bot.tree.command(name="stop")
async def stop(interaction: discord.Interaction):

    gid = interaction.guild.id
    queues[gid] = []

    if interaction.guild.voice_client:
        await interaction.guild.voice_client.stop()

    await interaction.response.send_message("Stopped", ephemeral=True)

# =========================
# LEAVE
# =========================
@bot.tree.command(name="leave")
async def leave(interaction: discord.Interaction):

    vc = interaction.guild.voice_client
    gid = interaction.guild.id

    if not vc:
        return await interaction.response.send_message("Not in voice.", ephemeral=True)

    queues.get(gid, []).clear()
    loop_mode[gid] = "off"

    await vc.disconnect()

    await interaction.response.send_message("Left voice channel")

# =========================
# RUN BOT
# =========================
bot.run("TOKEN")