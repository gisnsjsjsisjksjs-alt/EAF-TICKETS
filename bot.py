import os
import discord
from discord import app_commands

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = 1583494247942983753
TICKET_CATEGORY_ID = 1583494250023231581
STAFF_ROLE_IDS = [1583565258578989157, 1583586303000182794]

intents = discord.Intents.default()
intents.guilds = True
intents.members = True


class TicketClient(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        self.add_view(TicketPanelView())
        self.add_view(CloseTicketView())
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)


client = TicketClient()


class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="إغلاق التذكرة",
        style=discord.ButtonStyle.danger,
        custom_id="eaf_close_ticket",
    )
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("جاري إغلاق التذكرة...", ephemeral=True)
        if isinstance(interaction.channel, discord.TextChannel):
            await interaction.channel.delete(reason=f"Closed by {interaction.user}")


async def create_ticket_channel(interaction: discord.Interaction, ticket_type: str):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True)
        return

    category = guild.get_channel(TICKET_CATEGORY_ID)
    if not isinstance(category, discord.CategoryChannel):
        await interaction.response.send_message("لم يتم العثور على كاتيجوري التذاكر.", ephemeral=True)
        return

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user: discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True
        ),
        guild.me: discord.PermissionOverwrite(
            view_channel=True, send_messages=True, manage_channels=True
        ),
    }

    for role_id in STAFF_ROLE_IDS:
        role = guild.get_role(role_id)
        if role:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True
            )

    safe_name = f"{ticket_type}-{interaction.user.name}".lower().replace(" ", "-")[:90]
    channel = await guild.create_text_channel(
        name=safe_name,
        category=category,
        overwrites=overwrites,
        topic=f"Ticket by {interaction.user} ({interaction.user.id}) | Type: {ticket_type}",
    )

    embed = discord.Embed(
        title=f"تذكرة جديدة — {ticket_type}",
        description=f"مرحباً {interaction.user.mention}، اكتب تفاصيل طلبك هنا وسيتم الرد عليك من القيادة.",
        color=discord.Color.dark_gold(),
    )
    await channel.send(content=interaction.user.mention, embed=embed, view=CloseTicketView())
    await interaction.response.send_message(f"تم إنشاء التذكرة: {channel.mention}", ephemeral=True)


class TicketPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="تقديم للانضمام",
        style=discord.ButtonStyle.success,
        custom_id="eaf_ticket_apply",
    )
    async def apply_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket_channel(interaction, "apply")

    @discord.ui.button(
        label="بلاغ",
        style=discord.ButtonStyle.danger,
        custom_id="eaf_ticket_report",
    )
    async def report_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket_channel(interaction, "report")

    @discord.ui.button(
        label="دعم فني",
        style=discord.ButtonStyle.primary,
        custom_id="eaf_ticket_support",
    )
    async def support_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket_channel(interaction, "support")


@client.tree.command(name="setup_tickets", description="نشر لوحة التذاكر الخاصة بسيرفر حركات 2")
@app_commands.default_permissions(administrator=True)
async def setup_tickets(interaction: discord.Interaction):
    embed = discord.Embed(
        title="نظام التذاكر — Harekat 2",
        description="اختر نوع التذكرة المناسب من الأزرار بالأسفل لفتح روم خاص.",
        color=discord.Color.gold(),
    )
    await interaction.response.send_message(embed=embed, view=TicketPanelView())


@client.event
async def on_ready():
    print(f"Online as {client.user} | Ticket system synced to {GUILD_ID}", flush=True)


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing")
    client.run(TOKEN)
