import os
import discord
from discord import app_commands

# ================= الإعدادات =================
TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = 1583494247942983753

# إعدادات البلاغات (التكت)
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

# إعدادات العمليات (لو سبتهم 0 هينشر في نفس الروم اللي كتبت فيه الأمر)
OPS_CHANNEL_ID = int(os.getenv("OPS_CHANNEL_ID", "0"))
AAR_CHANNEL_ID = int(os.getenv("AAR_CHANNEL_ID", "0"))
COMMAND_ROLE_IDS = STAFF_ROLE_IDS

# ================= إعداد البوت =================
intents = discord.Intents.default()
intents.guilds = True
intents.members = True


class UnifiedBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.ops_state = {}

    async def setup_hook(self):
        # تسجيل الأزرار الدائمة للنظامين
        self.add_view(ReportPanelView())
        self.add_view(CloseReportView())
        self.add_view(OpsView())

        # مزامنة أوامر السلاش على السيرفر
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)


bot = UnifiedBot()


def is_command_staff(member: discord.abc.User) -> bool:
    if not isinstance(member, discord.Member):
        return False
    if member.guild_permissions.administrator:
        return True
    return any(r.id in COMMAND_ROLE_IDS for r in member.roles)


# ================= 1. نظام البلاغات (التكت) =================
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
    channel = bot.get_channel(REPORT_CHANNEL_ID)
    if channel is None:
        try:
            channel = await bot.fetch_channel(REPORT_CHANNEL_ID)
        except Exception as exc:
            print(f"Failed to fetch REPORT_CHANNEL_ID {REPORT_CHANNEL_ID}: {exc}", flush=True)
            return

    if not isinstance(channel, discord.TextChannel):
        print("REPORT_CHANNEL_ID is not a text channel.", flush=True)
        return

    async for message in channel.history(limit=30):
        if message.author == bot.user and message.embeds:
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


# ================= 2. نظام العمليات والتدريبات =================
def build_op_embed(data: dict) -> discord.Embed:
    locked = data["locked"]
    status_line = "🔴 **الحالة:** مقفول / قيد التنفيذ" if locked else "🟢 **الحالة:** مفتوح للتسجيل"
    color = discord.Color.from_rgb(139, 0, 0) if locked else discord.Color.from_rgb(212, 175, 55)

    def fmt_list(ids, empty_msg):
        if not ids:
            return f"*{empty_msg}*"
        return "\n".join(f"`{i+1:02d}` <@{uid}>" for i, uid in enumerate(ids))

    embed = discord.Embed(
        title=f"⚔️ إعلان عملية / تدريب — {data['branch'].upper()}",
        description=(
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"{status_line}\n"
            f"**📋 الإيجاز:**\n> {data['brief']}\n"
            "━━━━━━━━━━━━━━━━━━━━"
        ),
        color=color,
    )
    embed.add_field(name="🎖️ قائد العملية", value=f"<@{data['lead_id']}>", inline=True)
    embed.add_field(name="🕒 التوقيت", value=f"`{data['time_str']}`", inline=True)
    embed.add_field(name="🛡️ التشكيل", value=f"**{data['branch']}**", inline=True)

    embed.add_field(
        name=f"✅ القوة الجاهزة ({len(data['ready'])})",
        value=fmt_list(data["ready"], "لا يوجد عناصر جاهزة بعد"),
        inline=False,
    )
    embed.add_field(
        name=f"⏳ الاحتياط ({len(data['backup'])})",
        value=fmt_list(data["backup"], "لا يوجد احتياط"),
        inline=False,
    )
    embed.add_field(
        name=f"✖️ المعتذرون ({len(data['excused'])})",
        value=fmt_list(data["excused"], "لا يوجد معتذرون"),
        inline=False,
    )

    embed.set_author(name="HAREKAT 2 • OPERATIONS COMMAND")
    embed.set_footer(text="اضغط على الأزرار بالأسفل لتحديث موقفك • يُمنع التلاعب بالتسجيل")
    return embed


class OpsView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def _toggle(self, interaction: discord.Interaction, bucket: str):
        data = bot.ops_state.get(interaction.message.id)
        if not data:
            await interaction.response.send_message(
                "بيانات العملية غير متاحة بعد إعادة التشغيل.", ephemeral=True
            )
            return
        if data["locked"]:
            await interaction.response.send_message("التسجيل مقفول لهذه العملية.", ephemeral=True)
            return

        uid = interaction.user.id
        for k in ("ready", "backup", "excused"):
            data[k].discard(uid)
        data[bucket].add(uid)

        await interaction.response.edit_message(embed=build_op_embed(data), view=self)

    @discord.ui.button(label="جاهز", style=discord.ButtonStyle.success, custom_id="op_ready")
    async def ready_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._toggle(interaction, "ready")

    @discord.ui.button(label="احتياطي", style=discord.ButtonStyle.secondary, custom_id="op_backup")
    async def backup_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._toggle(interaction, "backup")

    @discord.ui.button(label="معتذر", style=discord.ButtonStyle.danger, custom_id="op_excused")
    async def excused_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._toggle(interaction, "excused")


class AARModal(discord.ui.Modal, title="تقرير ما بعد العملية (S.A.L.U.T.E)"):
    unit = discord.ui.TextInput(label="الوحدة / الفرع", placeholder="صاعقة / مظلات / استخبارات")
    summary = discord.ui.TextInput(label="ملخص التنفيذ", style=discord.TextInputStyle.paragraph)
    outcome = discord.ui.TextInput(label="النتيجة والتقييم", placeholder="ناجحة - ملاحظات...")

    async def on_submit(self, interaction: discord.Interaction):
        embed = discord.Embed(title="تقرير عملية (AAR)", color=discord.Color.blurple())
        embed.add_field(name="معد التقرير", value=interaction.user.mention, inline=True)
        embed.add_field(name="الوحدة", value=self.unit.value, inline=True)
        embed.add_field(name="الملخص", value=self.summary.value, inline=False)
        embed.add_field(name="النتيجة", value=self.outcome.value, inline=False)

        target = interaction.guild.get_channel(AAR_CHANNEL_ID) if AAR_CHANNEL_ID else interaction.channel
        if isinstance(target, discord.TextChannel):
            await target.send(embed=embed)
        await interaction.response.send_message("تم إرسال التقرير.", ephemeral=True)


@bot.tree.command(name="op_create", description="نشر إعلان عملية أو تدريب")
@app_commands.describe(branch="الفرع", time_str="الوقت", brief="تفاصيل مختصرة")
async def op_create(interaction: discord.Interaction, branch: str, time_str: str, brief: str):
    if not is_command_staff(interaction.user):
        await interaction.response.send_message("هذا الأمر للقيادة فقط.", ephemeral=True)
        return

    channel = interaction.guild.get_channel(OPS_CHANNEL_ID) if OPS_CHANNEL_ID else interaction.channel
    if not isinstance(channel, discord.TextChannel):
        await interaction.response.send_message("روم العمليات غير صالح.", ephemeral=True)
        return

    data = {
        "branch": branch,
        "time_str": time_str,
        "brief": brief,
        "lead_id": interaction.user.id,
        "locked": False,
        "ready": set(),
        "backup": set(),
        "excused": set(),
    }
    msg = await channel.send(embed=build_op_embed(data), view=OpsView())
    bot.ops_state[msg.id] = data
    await interaction.response.send_message(f"تم نشر العملية في {channel.mention}", ephemeral=True)


@bot.tree.command(name="op_lock", description="قفل التسجيل ومناداة الجاهزين")
async def op_lock(interaction: discord.Interaction, message_id: str):
    if not is_command_staff(interaction.user):
        await interaction.response.send_message("هذا الأمر للقيادة فقط.", ephemeral=True)
        return
    try:
        mid = int(message_id)
    except ValueError:
        await interaction.response.send_message("ID الرسالة غير صحيح.", ephemeral=True)
        return

    data = bot.ops_state.get(mid)
    if not data:
        await interaction.response.send_message("العملية غير موجودة في الذاكرة.", ephemeral=True)
        return

    data["locked"] = True
    channel = interaction.guild.get_channel(OPS_CHANNEL_ID) if OPS_CHANNEL_ID else interaction.channel
    if isinstance(channel, discord.TextChannel):
        msg = await channel.fetch_message(mid)
        await msg.edit(embed=build_op_embed(data), view=OpsView())
        mentions = " ".join(f"<@{i}>" for i in data["ready"])
        if mentions:
            await channel.send(f"تم قفل التسجيل — جاهز للتمركز: {mentions}")

    await interaction.response.send_message("تم قفل العملية.", ephemeral=True)


@bot.tree.command(name="after_action", description="إرسال تقرير ما بعد العملية")
async def after_action(interaction: discord.Interaction):
    if not is_command_staff(interaction.user):
        await interaction.response.send_message("هذا الأمر للقيادة فقط.", ephemeral=True)
        return
    await interaction.response.send_modal(AARModal())


# ================= تشغيل البوت =================
@bot.event
async def on_ready():
    print(f"Unified Bot (Tickets + Ops) online as {bot.user} | Guild {GUILD_ID}", flush=True)
    await ensure_panel_posted_once()


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing")
    bot.run(TOKEN)
