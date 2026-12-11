from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

import discord
from currency_app.models import CurrencySettings, Item

from ballsdex.core.utils.menus.old import ListPageSource, Pages
from settings.models import settings

if TYPE_CHECKING:
    from ballsdex.core.bot import BallsDexBot
    from bd_models.models import BallInstance


class ShopMenuSource(ListPageSource):
    def __init__(self, entries: list[Item], bot: "BallsDexBot", currency_settings: CurrencySettings):
        super().__init__(entries, per_page=1)
        self.bot = bot
        self.currency_settings = currency_settings

    async def format_page(self, menu: Pages, page: Item) -> discord.Embed:
        embed = discord.Embed(title=page.name, color=discord.Color.blurple())
        embed.set_footer(text=f"Item {menu.current_page + 1}/{menu.source.get_max_pages()}")
        emoji = str(self.bot.get_emoji(page.emoji_id)) if page.emoji_id else ""
        currency_emoji = self.bot.get_emoji(self.currency_settings.emoji_id) if self.currency_settings.emoji_id else ""

        if page.description:
            description = (
                f"{page.description}\n\n"
                f"Price: **{currency_emoji} {page.prize:,} {self.currency_settings.display_name(page.prize or 0)}**\n"
                f"Special: **{page.special.name if page.special else 'Any'}**\n"
            )
        else:
            description = (
                f"Price: **{currency_emoji} {page.prize:,} {self.currency_settings.display_name(page.prize or 0)}**\n"
                f"Special: **{page.special.name if page.special else 'Any'}**\n"
            )

        countryballs = [x async for x in page.balls.all()]
        if countryballs:
            description += f"# Possible {settings.plural_collectible_name.title()}\n"
            for countryball in countryballs:
                emoji = self.bot.get_emoji(countryball.cached_ball.emoji_id)
                if emoji:
                    description += f"- {emoji} {countryball.cached_ball.country}\n"
                else:
                    description += f"- {countryball.cached_ball.country}\n"
        else:
            description += f"Minimum Rarity: **{page.minimum_rarity}**\nMaximum Rarity: **{page.maximum_rarity}**\n"

        embed.description = description
        return embed


class PackBuySource(ListPageSource):
    def __init__(self, entries: list[BallInstance], bot: "BallsDexBot"):
        super().__init__(entries, per_page=1)
        self.bot = bot

    async def format_page(self, menu: Pages, page: BallInstance) -> dict:
        embed = discord.Embed(title=f"🎁 You got {page.countryball.country}!", color=discord.Color.gold())
        desc = f"📖 **Rarity:** {page.countryball.rarity}\n❤️ **Health:** {page.health}\n⚔️ **Attack:** {page.attack}\n"
        if page.specialcard:
            desc += f"⚡ **Special:** {page.specialcard.name}\n"
        embed.description = desc
        try:
            with ThreadPoolExecutor() as pool:
                buffer = await self.bot.loop.run_in_executor(pool, page.draw_card)
            file = discord.File(buffer, "card.webp")
            embed.set_image(url="attachment://card.webp")
        except OSError:
            file = discord.utils.MISSING
            embed.set_image(url=None)
        return {"embed": embed, "attachments": [file]}
