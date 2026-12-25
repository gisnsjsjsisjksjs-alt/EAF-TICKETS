import asyncio
import os
import re
import discord
from discord import app_commands
from discord.ext import commands

GUILD_ID = 1583494247942983753
GUILD_OBJ = discord.Object(id=GUILD_ID)

TICKET_CATEGORY_ID = 1583494250023231581
STAFF_ROLE_IDS = [1583565258578989157, 1583586303000182794]

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


def safe_channel_name(prefix: str, username: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "", username.lower())[:18] or "member"
    return f"{prefix}-{cleaned}"


async def create_ticket(interaction: discord.Interaction, ticket_type: str, prefix: str):
    guild = interaction.guild
    if guild is None:
        return

    category = guild.get_channel(TICKET_CATEGORY_ID)
    if not isinstance(category, discord.CategoryChannel):
        await interaction.response.send_message(
            "تعذر العثور على كاتيجوري التكتات. تأكد من الـ Category ID وصلاحيات البوت.",
            ephemeral=True,
        )
        return

    channel_name = safe_channel_name(prefix, interaction.user.name)
    for ch in category.text_channels:
        if ch.name == channel_name:
            await interaction.response.send_message(
                f"لديك تكت مفتوح بالفعل هنا: {ch.mention}",
                ephemeral=True,
            )
            return

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user: discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True,
            attach_files=True,
        ),
        guild.me: discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            manage_channels=True,
            read_message_history=True,
        ),
    }

    role_mentions = []
    for role_id in STAFF_ROLE_IDS:
        role = guild.get_role(role_id)
        if role is not None:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                attach_files=True,
            )
            role_mentions.append(role.mention)

    try:
        ticket_channel = await guild.create_text_channel(
            name=channel_name,
            category=category,
            overwrites=overwrites,
            reason=f"Ticket opened by {interaction.user} ({ticket_type})",
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            "البوت لا يملك صلاحية Manage Channels لإنشاء التكت.",
            ephemeral=True,
        )
        return

    embed = discord.Embed(
        title=f"تذكرة جديدة • {ticket_type}",
        description=(
            f"أهلاً {interaction.user.mention}!\n"
            f"تم فتح التكت الخاص بك بنجاح. برجاء كتابة التفاصيل وانتظار رد القيادة.\n\n"
            f"**ملاحظة:** هذه القناة سرية ولا يراها إلا أنت والإدارة المسؤولة فقط."
        ),
        color=discord.Color.dark_green(),
    )
    embed.set_footer(text="EAF Clan • Ticket System")

    mentions = " ".join([interaction.user.mention] + role_mentions)
    await ticket_channel.send(content=mentions, embed=embed, view=CloseTicketView())

    await interaction.response.send
