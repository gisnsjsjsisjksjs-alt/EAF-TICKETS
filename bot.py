import os
import discord

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = 1583494247942983753
REPORT_CHANNEL_ID = 1586005091188736071
TICKET_CATEGORY_ID = 1583494250023231581
STAFF_ROLE_IDS = [1583565258578989157, 1583586303000182794]

PANEL_TITLE = "نظام البلاغات الرسمي — Harekat 2"
PANEL_MARKER = "EAF_REPORT_PANEL_V1"

PANEL_DESCRIPTION = (
    "مرحباً بك في مركز البلاغات التابع لقيادة **Harekat 2**.\n"
    "تم تخصيص هذا النظام لاستقبال البلاغات الرسمية ومراجعتها بسرية كاملة من قِبل الجهات المختصة.\n\n"
    "**قواعد فتح واستخدام التكت (إلزامية):**\n"
    "1. **الجدية والوضوح:** اكتب تفاصيل البلاغ بدقة من أول رسالة (الاسم/الـ ID، الوقت، والواقعة).\n"
    "2. **الأدلة المطلوبة:** أرفق صور أو مقاطع أو روابط واضحة تدعم بلاغك؛ البلاغات غير المدعومة قد تُغلق.\n"
    "3. **ممنوع السبام والمنشن:** لا تكرر الرسائل ولا تمنشن القيادة أكثر من مرة إلا للضرورة القصوى.\n"
    "4. **عدم فتح تذاكر مكررة:** يُمنع فتح أكثر من بلاغ لنفس الموضوع في نفس الوقت.\n"
    "5. **الالتزام بالاحترام:** أي إساءة داخل التكت تعرضك للعقوبة أو حظر استخدام النظام.\n"
    "6. **الإغلاق بعد الانتهاء:** بعد انتهاء المراجعة، اضغط على زر إغلاق البلاغ أو انتظر قرار الإدارة.\n\n"
    "اضغط على زر **بلاغ** بالأسفل لفتح روم خاص بك."
)

intents = discord.Intents.default()
intents.guilds = True
intents.members = True


class ReportClient(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)

    async def setup_hook(self):
        self.add_view(ReportPanelView())
        self.add_view(CloseReportView())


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
        await interaction.response.send_message("جاري إغلاق البلاغ وحفظ السجل...", ephemeral=True)
        if isinstance(interaction.channel, discord.TextChannel):
            await interaction.channel.delete(reason=f"Report closed by {interaction.user}")


async def create_report_channel(interaction: discord.Interaction):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("هذا النظام يعمل داخل السيرفر فقط.", ephemeral=True)
        return

    category = guild.get_channel(TICKET_CATEGORY_ID)
    if not isinstance(category, discord.CategoryChannel):
        await interaction.response.send_message("لم يتم العثور على كاتيجوري البلاغات.", ephemeral=True)
        return

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user: discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True, attach_files=True
        ),
        guild.me: discord.PermissionOverwrite(
            view_channel=True, send_messages=True, manage_channels=True, read_message_history=True
        ),
    }

    for role_id in STAFF_ROLE_IDS:
        role = guild.get_role(role_id)
        if role:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True, attach_files=True
            )

    safe_name = f"report-{interaction.user.name}".lower().replace(" ", "-")[:90]
    channel = await guild.create_text_channel(
        name=safe_name,
        category=category,
        overwrites=overwrites,
        topic=f"Report by {interaction.user} ({interaction.user.id}) | {PANEL_MARKER}",
    )

    staff_mentions = " ".join(f"<@&{rid}>" for rid in STAFF_ROLE_IDS)
    embed = discord.Embed(
        title="تذكرة بلاغ جديدة — Harekat 2",
        description=(
            f"مرحباً {interaction.user.mention}، تم فتح بلاغك بنجاح.\n\n"
            "**يرجى تزويدنا بالآتي قبل بدء المراجعة:**\n"
            "• الطرف المُبلّغ عنه (الاسم / اليوزر / الـ ID)\n"
            "• ملخص مختصر ودقيق للواقعة\n"
            "• الأدلة (صور / فيديو / إثباتات)\n\n"
            "التزم بالقواعد أعلاه لحين رد القيادة."
        ),
        color=discord.Color.red(),
    )
    await channel.send(
        content=f"{interaction.user.mention} {staff_mentions}".strip(),
        embed=embed,
        view=CloseReportView(),
    )
    await interaction.response.send_message(f"تم فتح روم البلاغ الخاص بك: {channel.mention}", ephemeral=True)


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


async def ensure_panel_posted_once():
    channel = client.get_channel(REPORT_CHANNEL_ID)
    if channel is None:
        try:
            channel = await client.fetch_channel(REPORT_CHANNEL_ID)
        except Exception as exc:
            print(f"Failed to fetch REPORT_CHANNEL_ID {REPORT_CHANNEL_ID}: {exc}", flush=True)
            return

    if not isinstance(channel, discord.TextChannel):
        print("REPORT_CHANNEL_ID is not a text channel.", flush=True)
        return

    async for message in channel.history(limit=30):
        if message.author == client.user and message.embeds:
            footer_text = message.embeds[0].footer.text or ""
            if PANEL_MARKER in footer_text:
                print("Report panel already exists; skipping duplicate post.", flush=True)
                return

    embed = discord.Embed(
        title=PANEL_TITLE,
        description=PANEL_DESCRIPTION,
        color=discord.Color.dark_red(),
    )
    embed.set_footer(text=f"Harekat 2 Security & Reports | {PANEL_MARKER}")
    await channel.send(embed=embed, view=ReportPanelView())
    print(f"Report panel posted once in #{channel.name} ({channel.id}).", flush=True)


@client.event
async def on_ready():
    print(f"Online as {client.user} | Guild {GUILD_ID}", flush=True)
    await ensure_panel_posted_once()


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing")
    client.run(TOKEN)
