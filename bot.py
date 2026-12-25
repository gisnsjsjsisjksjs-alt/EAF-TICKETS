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


class ReportClient(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        self.add_view(ReportPanelView())
        self.add_view(CloseReportView())
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)


client = ReportClient()


class CloseReportView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="إغلاق البلاغ",
        style=discord.ButtonStyle.danger,
        custom_id="eaf_close_report",
    )
    async def close_report(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("جاري إغلاق البلاغ...", ephemeral=True)
        if isinstance(interaction.channel, discord.TextChannel):
            await interaction.channel.delete(reason=f"Report closed by {interaction.user}")


async def create_report_channel(interaction: discord.Interaction):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True)
        return

    category = guild.get_channel(TICKET_CATEGORY_ID)
    if not isinstance(category, discord.CategoryChannel):
        await interaction.response.send_message("لم يتم العثور على كاتيجوري البلاغات.", ephemeral=True)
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

    safe_name = f"report-{interaction.user.name}".lower().replace(" ", "-")[:90]
    channel = await guild.create_text_channel(
        name=safe_name,
        category=category,
        overwrites=overwrites,
        topic=f"Report by {interaction.user} ({interaction.user.id})",
    )

    embed = discord.Embed(
        title="بلاغ جديد — Harekat 2",
        description=f"مرحباً {interaction.user.mention}، اكتب تفاصيل البلاغ والأدلة هنا وسيتم مراجعته من القيادة.",
        color=discord.Color.red(),
    )
    await channel.send(content=interaction.user.mention, embed=embed, view=CloseReportView())
    await interaction.response.send_message(f"تم فتح روم البلاغ: {channel.mention}", ephemeral=True)


class ReportPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="بلاغ",
        style=discord.ButtonStyle.danger,
        custom_id="eaf_open_report",
    )
    async def open_report(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_report_channel(interaction)


@client.tree.command(name="setup_reports", description="نشر لوحة البلاغات الخاصة بسيرفر حركات 2")
@app_commands.default_permissions(administrator=True)
async def setup_reports(interaction: discord.Interaction):
    embed = discord.Embed(
        title="نظام البلاغات — Harekat 2",
        description="اضغط على زر **بلاغ** بالأسفل لفتح روم خاص وإرسال بلاغك.",
        color=discord.Color.dark_red(),
    )
    await interaction.response.send_message(embed=embed, view=ReportPanelView())


@client.event
async def on_ready():
    print(f"Online as {client.user} | Report system synced to {GUILD_ID}", flush=True)


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing")
    client.run(TOKEN)
