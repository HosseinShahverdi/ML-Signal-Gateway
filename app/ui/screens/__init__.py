"""Screen registry. Screens are built lazily on first visit."""
from __future__ import annotations

from PySide6.QtWidgets import QWidget


def build_screen(key: str, eng, win) -> QWidget:
    from . import client, content, money, signals, strategies, users, workspace

    registry = {
        "workspace": workspace.WorkspaceScreen,
        "data": workspace.DataScreen,
        "train": workspace.TrainScreen,
        "models": workspace.ModelsScreen,
        "strategies": strategies.StrategiesScreen,
        "strategy_wizard": strategies.WizardScreen,
        "signals": signals.SignalsScreen,
        "publish": signals.PublishScreen,
        "trades": signals.TradesScreen,
        "users": users.UsersScreen,
        "roles": users.RolesScreen,
        "codes": users.AccessCodesScreen,
        "plans": money.PlansScreen,
        "payments": money.PaymentsScreen,
        "exchanges": money.ExchangesScreen,
        "app_control": content.AppControlScreen,
        "legal": content.LegalScreen,
        "risk": content.RiskScreen,
        "settings": content.SettingsScreen,
        "client_autotrade": client.ClientAutoTradeScreen,
        "client_signals": client.ClientSignalsScreen,
        "client_strategies": client.ClientStrategiesScreen,
        "client_models": client.ClientModelsScreen,
        "client_account": client.ClientAccountScreen,
        "client_settings": client.ClientSettingsScreen,
    }
    return registry[key](eng, win)
