from typing import Optional, TYPE_CHECKING
import tcod
import textwrap
from tcod.event_constants import K_KP_ENTER
from equipment_types import EquipmentType
from event_handlers.ask_user_event_handler import AskUserEventHandler
from event_handlers.base_event_handler import ActionOrHandler
import color
import ui_theme
from actions import DropItem, EquipAction
from entity import Item

if TYPE_CHECKING:
    from components.equippable import Ammo


class InventoryEventHandler(AskUserEventHandler):
    """This handler lets the user select an item.

    What happens then depends on the subclass.
    """

    TITLE = "<missing title>"

    def __init__(self, engine):
        super().__init__(engine)
        self.selected_index = 0  # Track the currently selected item

    def on_render(self, console: tcod.console.Console) -> None:
        """Render a framed inventory list and item description panel."""
        super().on_render(console)
        number_of_items_in_inventory = len(self.engine.player.inventory.items)

        height = console.height - 8
        width = console.width - 6
        x = 3
        y = 3

        left_width = 32
        right_x = x + left_width
        right_width = width - left_width

        ui_theme.draw_panel(
            console,
            x=x,
            y=y,
            width=left_width,
            height=height // 3,
            title=self.TITLE,
            border_color=color.ui_border_bright,
            title_color=color.ui_accent_bright,
            bg=color.ui_panel,
        )

        # Draw a larger panel for the item description.
        ui_theme.draw_panel(
            console,
            x=right_x,
            y=y,
            width=right_width,
            height=height,
            title="Description",
            border_color=color.ui_border_bright,
            title_color=color.ui_accent_bright,
            bg=color.ui_panel,
        )

        if number_of_items_in_inventory > 0:
            # Group items by type and count occurrences
            item_counts = {}
            for item in self.engine.player.inventory.items:
                item_name = item.name
                if item_name in item_counts:
                    item_counts[item_name]["count"] += 1
                else:
                    item_counts[item_name] = {"count": 1, "item": item}

            selected_item = None
            for i, (item_name, item_info) in enumerate(item_counts.items()):
                item = item_info["item"]
                item_key = chr(ord("a") + i)
                is_equipped = self.engine.player.equipment.item_is_equipped(item)
                is_ammo = (
                    item.equippable
                    and item.equippable.equipment_type == EquipmentType.AMMO
                )
                suffix = f"{item_name} (x{item_info['count']})"

                if is_ammo:
                    ammo = item.equippable
                    if isinstance(ammo, Ammo):  # Type check to satisfy mypy
                        ammo_amount = ammo.amount
                        suffix = f"{suffix} ({ammo_amount})"

                if is_equipped:
                    suffix = f"{suffix} (E)"

                row_y = y + i + 1
                is_selected = i == self.selected_index

                if is_selected:
                    selected_item = item
                    console.draw_rect(
                        x + 1,
                        row_y,
                        left_width - 2,
                        1,
                        ch=ord(" "),
                        bg=color.ui_selection_bg,
                    )
                    console.print(
                        x + 1,
                        row_y,
                        "»",
                        fg=color.ui_accent_bright,
                        bg=color.ui_selection_bg,
                    )
                    fg_text = color.ui_selection_fg
                else:
                    fg_text = color.ui_text

                prefix = f"({item_key}) "
                max_name_len = left_width - 3 - len(prefix) - 2
                if len(suffix) > max_name_len:
                    suffix = suffix[: max(1, max_name_len)]
                console.print(
                    x + 2,
                    row_y,
                    prefix,
                    fg=color.ui_muted if not is_selected else fg_text,
                    bg=color.ui_selection_bg if is_selected else None,
                )
                glyph_x = x + 2 + len(prefix)
                console.print(
                    glyph_x,
                    row_y,
                    item.char,
                    fg=item.color,
                    bg=color.ui_selection_bg if is_selected else None,
                )
                console.print(
                    glyph_x + 2,
                    row_y,
                    suffix,
                    fg=fg_text,
                    bg=color.ui_selection_bg if is_selected else None,
                )

            if selected_item is not None:
                desc_x = right_x + 2
                desc_y = y + 2
                max_desc_width = right_width - 4
                console.print(
                    desc_x,
                    y + 1,
                    selected_item.name,
                    fg=color.ui_accent_bright,
                )
                if selected_item.description:
                    wrapped_description = textwrap.wrap(
                        selected_item.description, width=max_desc_width
                    )
                    for j, line in enumerate(wrapped_description):
                        if desc_y + j < y + height - 1:
                            console.print(desc_x, desc_y + j, line, fg=color.ui_text)
        else:
            console.draw_rect(
                x + 1,
                y + 1,
                left_width - 2,
                1,
                ch=ord(" "),
                bg=color.ui_panel,
            )
            console.print(
                x + 2, y + 1, "(Empty)", fg=color.ui_muted
            )
            console.print(
                right_x + 2, y + 2, "Your pack is empty.", fg=color.ui_muted
            )

        console.print(
            right_x + 2,
            y + height - 2,
            "Enter: use / equip    Esc: close",
            fg=color.ui_muted,
        )

    def ev_keydown(self, event: tcod.event.KeyDown) -> Optional[ActionOrHandler]:
        player = self.engine.player
        key = event.sym
        index = key - tcod.event.KeySym.a

        if 0 <= index <= 26:
            try:
                selected_item = player.inventory.items[index]
            except IndexError:
                self.engine.message_log.add_message("Invalid entry.", color.invalid)
                return None
            return self.on_item_selected(selected_item)

        if key == tcod.event.KeySym.UP:
            if self.selected_index > 0:
                self.selected_index -= 1
            return None
        elif key == tcod.event.KeySym.DOWN:
            if self.selected_index < len(player.inventory.items) - 1:
                self.selected_index += 1
            return None
        elif key in (tcod.event.KeySym.RETURN, tcod.event.KeySym, K_KP_ENTER):
            return self.on_item_selected(player.inventory.items[self.selected_index])

        return super().ev_keydown(event)

    def on_item_selected(self, item: Item) -> Optional[ActionOrHandler]:
        if item.consumable:
            return item.consumable.get_action(self.engine.player)
        elif item.equippable:
            return EquipAction(self.engine.player, item)
        else:
            return None


class InventoryActivateHandler(InventoryEventHandler):
    """Handle using an inventory item."""

    TITLE = "Inventory"

    def on_item_selected(self, item: Item) -> Optional[ActionOrHandler]:
        if item.consumable:
            return item.consumable.get_action(self.engine.player)
        elif item.equippable:
            return EquipAction(self.engine.player, item)
        else:
            return None


class InventoryDropHandler(InventoryEventHandler):
    """Handle dropping an inventory item."""

    TITLE = "Select an item to drop"

    def on_item_selected(self, item: Item) -> Optional[ActionOrHandler]:
        """Drop this item."""
        return DropItem(self.engine.player, item)
