from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...core import tokens as T
from ...core.store import Store


class Screen(QWidget):
    topics: tuple[str, ...] = ()

    def __init__(self, store: Store, win):
        super().__init__()
        self.store, self.win = store, win
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(T.GAP + 2, T.GAP + 2, T.GAP + 2, T.GAP + 2)
        self.root.setSpacing(T.GAP)
        self.build()
        if self.topics:
            store.subscribe(self._on_topic)

    def build(self) -> None:  # pragma: no cover - overridden
        pass

    def _on_topic(self, topic: str) -> None:
        if topic in self.topics and self.isVisible():
            self.refresh(topic)

    def refresh(self, topic: str) -> None:
        pass

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh("show")
