"""Tasks of the pool as a to-do list."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import PoolWiseEntity
from .tasks import STATUS_DONE

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolWiseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the list of tasks."""
    async_add_entities([PoolWiseTasks(entry.runtime_data)])


class PoolWiseTasks(PoolWiseEntity, TodoListEntity):
    """What PoolWise needs the user to do.

    The items come from PoolWise: they cannot be added or renamed. Marking
    one as done tells PoolWise it was done; deleting it puts it aside.
    """

    _platform = "todo"
    _attr_supported_features = (
        TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        super().__init__(coordinator, "tasks")

    @property
    def todo_items(self) -> list[TodoItem]:
        """The tasks, the open ones first."""
        items: list[TodoItem] = []
        for task in self.coordinator.tasks.ordered():
            done = task["status"] == STATUS_DONE
            updated = task.get("completed_at") if done else task.get("updated")
            items.append(
                TodoItem(
                    uid=task["uid"],
                    summary=task["title"],
                    description=task["description"],
                    status=(
                        TodoItemStatus.COMPLETED
                        if done
                        else TodoItemStatus.NEEDS_ACTION
                    ),
                    completed=(
                        dt_util.as_local(datetime.fromisoformat(updated))
                        if done and updated
                        else None
                    ),
                )
            )
        return items

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Only the status can change: done means done."""
        if item.uid is None:
            return
        if item.status == TodoItemStatus.COMPLETED:
            await self.coordinator.tasks.async_complete(item.uid)

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Put tasks aside: they come back later if still needed."""
        for uid in uids:
            await self.coordinator.tasks.async_dismiss(uid)
