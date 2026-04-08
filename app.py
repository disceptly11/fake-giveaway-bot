import discord
from discord.ext import commands, tasks
from datetime import datetime, timedelta
import json
import os

# Bot setup
intents = discord.Intents.all()
bot = commands.Bot(command_prefix='-', intents=intents)

# Store active giveaways
active_giveaways = {}

class Giveaway:
    def __init__(self, message_id, channel_id, end_time, prize, winner_id, host_id):
        self.message_id = message_id
        self.channel_id = channel_id
        self.end_time = end_time
        self.prize = prize
        self.winner_id = int(winner_id)
        self.host_id = host_id
        self.ended = False

def load_giveaways():
    if os.path.exists('giveaways.json'):
        try:
            with open('giveaways.json', 'r') as f:
                data = json.load(f)
                for giveaway_data in data:
                    giveaway = Giveaway(
                        giveaway_data['message_id'],
                        giveaway_data['channel_id'],
                        datetime.fromisoformat(giveaway_data['end_time']),
                        giveaway_data['prize'],
                        giveaway_data['winner_id'],
                        giveaway_data['host_id']
                    )
                    giveaway.ended = giveaway_data['ended']
                    active_giveaways[giveaway.message_id] = giveaway
                print(f"Loaded {len(active_giveaways)} giveaways")
        except Exception as e:
            print(f"Error loading giveaways: {e}")

def save_giveaways():
    try:
        data = []
        for giveaway in active_giveaways.values():
            data.append({
                'message_id': giveaway.message_id,
                'channel_id': giveaway.channel_id,
                'end_time': giveaway.end_time.isoformat(),
                'prize': giveaway.prize,
                'winner_id': giveaway.winner_id,
                'host_id': giveaway.host_id,
                'ended': giveaway.ended
            })
        with open('giveaways.json', 'w') as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Error saving giveaways: {e}")

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    load_giveaways()
    check_giveaways.start()
    print(f"Watching {len(active_giveaways)} active giveaways")

@bot.command(name='asdf')
@commands.has_permissions(administrator=True)
async def create_giveaway(ctx, time: str, *, args: str):
    """
    Create a giveaway with a HIDDEN predetermined winner
    Usage: -asdf 30s "Gaming Mouse" #general 123456789012345678
    """
    
    # Parse the arguments
    try:
        # Find the last part which should be the user ID
        parts = args.rsplit(' ', 2)
        if len(parts) < 2:
            await ctx.send("❌ Usage: `-asdf 30s \"Prize\" #channel 123456789`")
            return
        
        prize = parts[0].strip('"')
        channel_mention = parts[1]
        winner_id = parts[2]
        
        # Extract channel ID from mention
        channel_id = int(''.join(filter(str.isdigit, channel_mention)))
        channel = bot.get_channel(channel_id)
        if not channel:
            await ctx.send("❌ Invalid channel! Please mention a valid channel like #general")
            return
        
    except Exception as e:
        await ctx.send(f"❌ Usage: `-asdf 30s \"Prize\" #channel 123456789`\nError: {e}")
        return
    
    # Parse time (FIXED)
    try:
        duration = int(time[:-1])
        unit = time[-1].lower()
        
        current_time = datetime.now()
        
        if unit == 's':
            end_time = current_time + timedelta(seconds=duration)
            print(f"Setting {duration} seconds giveaway - Ends at: {end_time}")
        elif unit == 'm':
            end_time = current_time + timedelta(minutes=duration)
            print(f"Setting {duration} minutes giveaway - Ends at: {end_time}")
        elif unit == 'h':
            end_time = current_time + timedelta(hours=duration)
            print(f"Setting {duration} hours giveaway - Ends at: {end_time}")
        elif unit == 'd':
            end_time = current_time + timedelta(days=duration)
            print(f"Setting {duration} days giveaway - Ends at: {end_time}")
        else:
            await ctx.send("❌ Invalid time format! Use: 30s, 5m, 2h, 1d")
            return
    except (ValueError, IndexError) as e:
        await ctx.send(f"❌ Invalid time format! Use: 30s, 5m, 2h, 1d\nError: {e}")
        return
    
    # Validate winner ID
    try:
        winner_id = int(winner_id)
        winner = await bot.fetch_user(winner_id)
        if not winner:
            await ctx.send("❌ Invalid user ID! User not found.")
            return
    except:
        await ctx.send("❌ Invalid user ID! Please provide a valid Discord user ID.")
        return
    
    # Create giveaway embed
    embed = discord.Embed(
        title="🎉 GIVEAWAY 🎉",
        description=f"**Prize:** {prize}\n"
                    f"**Hosted by:** {ctx.author.mention}\n"
                    f"**Ends:** <t:{int(end_time.timestamp())}:R>\n\n"
                    f"**React with 🎉 to enter!**",
        color=discord.Color.gold()
    )
    embed.set_footer(text="Good luck everyone!")
    
    # Send giveaway message
    giveaway_msg = await channel.send(embed=embed)
    await giveaway_msg.add_reaction("🎉")
    
    # Store giveaway
    giveaway = Giveaway(
        giveaway_msg.id,
        channel.id,
        end_time,
        prize,
        winner_id,
        ctx.author.id
    )
    active_giveaways[giveaway_msg.id] = giveaway
    save_giveaways()
    
    # Send confirmation to admin
    await ctx.send(f"✅ Giveaway created in {channel.mention}!\n"
                   f"🎁 Prize: {prize}\n"
                   f"⏰ Ends: {end_time.strftime('%Y-%m-%d %H:%M:%S')} (in {duration}{unit})\n"
                   f"👑 **Predetermined winner:** {winner.mention}\n"
                   f"📝 Message ID: `{giveaway_msg.id}`")
    
    print(f"Giveaway created - Current time: {datetime.now()}, Ends at: {end_time}")

@tasks.loop(seconds=5)
async def check_giveaways():
    current_time = datetime.now()
    to_end = []
    
    for message_id, giveaway in active_giveaways.items():
        if not giveaway.ended and current_time >= giveaway.end_time:
            to_end.append(giveaway)
            print(f"Giveaway should end now: {giveaway.prize} - Current: {current_time}, End: {giveaway.end_time}")
    
    for giveaway in to_end:
        await end_giveaway(giveaway)

async def end_giveaway(giveaway):
    try:
        print(f"Ending giveaway: {giveaway.prize}")
        
        channel = bot.get_channel(giveaway.channel_id)
        if not channel:
            print(f"Channel {giveaway.channel_id} not found")
            return
        
        try:
            message = await channel.fetch_message(giveaway.message_id)
        except Exception as e:
            print(f"Could not fetch message: {e}")
            return
        
        # Get the predetermined winner
        winner = await bot.fetch_user(giveaway.winner_id)
        
        # Create new embed for ended giveaway
        new_embed = discord.Embed(
            title="🎉 GIVEAWAY ENDED 🎉",
            description=f"**Prize:** {giveaway.prize}\n"
                        f"**Hosted by:** <@{giveaway.host_id}>\n"
                        f"**Winner:** {winner.mention}\n\n"
                        f"🎊 Congratulations {winner.mention}! 🎊",
            color=discord.Color.green()
        )
        
        await message.edit(embed=new_embed)
        
        # Send winner announcement
        announce_embed = discord.Embed(
            title="🎉 GIVEAWAY WINNER 🎉",
            description=f"**{winner.mention}** won **{giveaway.prize}**!\n\n"
                        f"Contact <@{giveaway.host_id}> to claim your prize!",
            color=discord.Color.gold()
        )
        await channel.send(embed=announce_embed)
        
        # DM the winner
        try:
            dm_embed = discord.Embed(
                title="🎉 YOU WON A GIVEAWAY! 🎉",
                description=f"You won **{giveaway.prize}** in {channel.mention}!\n\n"
                            f"Please contact <@{giveaway.host_id}> to claim your prize.",
                color=discord.Color.green()
            )
            await winner.send(embed=dm_embed)
        except:
            pass
        
        giveaway.ended = True
        save_giveaways()
        print(f"Giveaway ended successfully - Winner: {winner.name}")
        
    except Exception as e:
        print(f"Error ending giveaway: {e}")

@bot.command(name='endgiveaway')
@commands.has_permissions(administrator=True)
async def end_giveaway_early(ctx, message_id: int):
    """Manually end a giveaway early"""
    if message_id in active_giveaways:
        giveaway = active_giveaways[message_id]
        if not giveaway.ended:
            await end_giveaway(giveaway)
            await ctx.send(f"✅ Giveaway ended early!")
        else:
            await ctx.send("❌ This giveaway has already ended!")
    else:
        await ctx.send("❌ Giveaway not found!")

@bot.command(name='listgiveaways')
@commands.has_permissions(administrator=True)
async def list_giveaways(ctx):
    """List all active giveaways"""
    active = [g for g in active_giveaways.values() if not g.ended]
    
    if not active:
        await ctx.send("No active giveaways!")
        return
    
    embed = discord.Embed(
        title=f"Active Giveaways ({len(active)})",
        color=discord.Color.blue()
    )
    
    for giveaway in active:
        winner = await bot.fetch_user(giveaway.winner_id)
        time_left = giveaway.end_time - datetime.now()
        
        embed.add_field(
            name=f"🎁 {giveaway.prize[:50]}",
            value=f"**Message ID:** `{giveaway.message_id}`\n"
                  f"**Channel:** <#{giveaway.channel_id}>\n"
                  f"**Time left:** {time_left.total_seconds():.0f} seconds\n"
                  f"**Hidden Winner:** {winner.mention}",
            inline=False
        )
    
    await ctx.send(embed=embed)

@bot.command(name='cancelgiveaway')
@commands.has_permissions(administrator=True)
async def cancel_giveaway(ctx, message_id: int):
    """Cancel a giveaway"""
    if message_id in active_giveaways:
        giveaway = active_giveaways[message_id]
        if not giveaway.ended:
            try:
                channel = bot.get_channel(giveaway.channel_id)
                message = await channel.fetch_message(message_id)
                
                embed = message.embeds[0]
                embed.title = "❌ GIVEAWAY CANCELLED ❌"
                embed.description = f"**Prize:** {giveaway.prize}\n" \
                                    f"**Status:** Cancelled by {ctx.author.mention}"
                embed.color = discord.Color.red()
                await message.edit(embed=embed)
                
                del active_giveaways[message_id]
                save_giveaways()
                await ctx.send(f"✅ Giveaway cancelled!")
            except Exception as e:
                await ctx.send(f"❌ Error: {e}")
        else:
            await ctx.send("❌ This giveaway has already ended!")
    else:
        await ctx.send("❌ Giveaway not found!")

@bot.command(name='timecheck')
async def time_check(ctx):
    """Check the bot's current time (for debugging)"""
    now = datetime.now()
    await ctx.send(f"Bot's current time: {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
                   f"Timestamp: {int(now.timestamp())}")

# Error handling
@create_giveaway.error
async def create_giveaway_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You need administrator permissions!")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("❌ Usage: `-asdf 30s \"Prize\" #channel 123456789`")
    else:
        await ctx.send(f"❌ Error: {error}")

# Run the bot
if __name__ == "__main__":
    bot.run('ODM0NTk1MTU5MDY0MDUxNzg0.GdSAar.7hJ--8_SAYsDX6Ogm8KsUTbVlwTZrhVZnOxCbc')
