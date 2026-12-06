"""Builds the Qt stylesheet from the design tokens. Flat surfaces, hairline borders."""
from __future__ import annotations

from . import tokens as T
from .tokens import Palette


def stylesheet(p: Palette, rtl: bool = False, normal: bool = False) -> str:
    r = T.RADIUS
    row = 32 if normal else 26
    return f"""
* {{ font-size: {T.FONT_BODY}px; color: {p.text}; outline: 0; }}
QMainWindow, QWidget#Root {{ background: {p.background}; }}
QWidget {{ background: transparent; }}
QToolTip {{ background: {p.panel}; color: {p.text}; border: 1px solid {p.border}; padding: 4px; }}

/* Sidebar */
QFrame#Sidebar {{ background: {p.sidebar}; border: none;
  border-{'left' if rtl else 'right'}: 1px solid {p.border}; }}
QLabel#Brand {{ font-size: {T.FONT_TITLE}px; font-weight: 700; }}
QPushButton#NavItem {{ text-align: {'right' if rtl else 'left'}; border: none; border-radius: {r}px;
  padding: 0 8px; height: {row}px; min-height: {row}px; color: {p.muted}; }}
QPushButton#NavItem:hover {{ background: {p.hover}; color: {p.text}; }}
QPushButton#NavItem:checked {{ background: {p.selected}; color: {p.text}; font-weight: 600; }}
QPushButton#NavItem:disabled {{ color: {p.border}; }}

/* Top bar */
QFrame#TopBar {{ background: {p.sidebar}; border: none; border-bottom: 1px solid {p.border}; }}
QLabel#Pill {{ border: 1px solid {p.border}; border-radius: 10px; padding: 1px 8px; color: {p.muted};
  font-size: {T.FONT_SMALL}px; }}

/* Cards */
QFrame#Card {{ background: {p.panel}; border: 1px solid {p.border}; border-radius: {r}px; }}
QFrame#Row {{ background: {p.row}; border: 1px solid transparent; border-radius: {r}px; }}
QFrame#Row:hover {{ border-color: {p.border}; }}
QFrame#RowSel {{ background: {p.selected}; border: 1px solid {p.accent}; border-radius: {r}px; }}
QFrame#Hairline {{ background: {p.border}; max-height: 1px; min-height: 1px; border: none; }}
QLabel#Title {{ font-size: {T.FONT_TITLE}px; font-weight: 700; }}
QLabel#H2 {{ font-size: 18px; font-weight: 700; }}
QLabel#Muted, QLabel#Small {{ color: {p.muted}; font-size: {T.FONT_SMALL}px; }}
QLabel#Value {{ font-weight: 600; }}
QLabel#Big {{ font-size: 20px; font-weight: 700; }}
QLabel#Mono, QPlainTextEdit#Mono {{ font-family: Consolas, 'Cascadia Mono', 'DejaVu Sans Mono', monospace;
  font-size: 11px; }}
QLabel#Section {{ color: {p.muted}; font-size: 10px; font-weight: 700; letter-spacing: 0.5px; }}

/* Buttons */
QPushButton {{ background: {p.row}; border: 1px solid {p.border}; border-radius: {r}px;
  padding: 0 10px; min-height: {T.BUTTON_H - 2}px; max-height: {T.BUTTON_H}px; }}
QPushButton:hover {{ border-color: {p.accent}; }}
QPushButton:pressed {{ background: {p.selected}; }}
QPushButton:disabled {{ color: {p.muted}; }}
QPushButton#Primary {{ background: {p.accent}; color: {p.accent_text}; border-color: {p.accent}; font-weight: 600; }}
QPushButton#Primary:hover {{ background: {p.accent}; border-color: {p.text}; }}
QPushButton#Primary:disabled {{ background: {p.row}; color: {p.muted}; border-color: {p.border}; }}
QPushButton#Danger {{ background: transparent; color: {T.DANGER}; border-color: {T.DANGER}; }}
QPushButton#DangerSolid {{ background: {T.DANGER}; color: white; border-color: {T.DANGER}; font-weight: 700; }}
QPushButton#Ghost {{ background: transparent; border-color: transparent; color: {p.muted}; }}
QPushButton#Ghost:hover {{ color: {p.text}; border-color: {p.border}; }}
QPushButton#Chip {{ min-height: {T.CHIP_H - 2}px; max-height: {T.CHIP_H}px; border-radius: 10px;
  padding: 0 8px; font-size: {T.FONT_SMALL}px; color: {p.muted}; background: transparent; }}
QPushButton#Chip:checked {{ background: {p.selected}; color: {p.text}; border-color: {p.accent}; }}
QPushButton#Seg {{ border-radius: 0; margin: 0; background: {p.row}; color: {p.muted}; padding: 0 10px; }}
QPushButton#Seg:checked {{ background: {p.accent}; color: {p.accent_text}; border-color: {p.accent}; }}

/* Inputs */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit, QPlainTextEdit, QTextEdit {{
  background: {p.row}; border: 1px solid {p.border}; border-radius: {r}px; padding: 2px 6px;
  min-height: 22px; selection-background-color: {p.accent}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus,
QTextEdit:focus {{ border-color: {p.accent}; }}
QComboBox::drop-down {{ border: none; width: 16px; }}
QComboBox QAbstractItemView {{ background: {p.panel}; border: 1px solid {p.border};
  selection-background-color: {p.selected}; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; }}
QCheckBox {{ spacing: 6px; }}
QCheckBox::indicator {{ width: 12px; height: 12px; border: 1px solid {p.border}; border-radius: 3px;
  background: {p.row}; }}
QCheckBox::indicator:checked {{ background: {p.accent}; border-color: {p.accent}; }}
QRadioButton::indicator {{ width: 12px; height: 12px; border: 1px solid {p.border}; border-radius: 6px;
  background: {p.row}; }}
QRadioButton::indicator:checked {{ background: {p.accent}; border-color: {p.accent}; }}

/* Tables */
QTableWidget, QTableView {{ background: {p.panel}; border: none; gridline-color: transparent;
  selection-background-color: {p.selected}; selection-color: {p.text}; alternate-background-color: {p.row}; }}
QTableWidget::item {{ padding: 0 6px; border-bottom: 1px solid {p.border}; }}
QHeaderView::section {{ background: {p.panel}; color: {p.muted}; border: none;
  border-bottom: 1px solid {p.border}; padding: 0 6px; height: 24px; font-size: {T.FONT_SMALL}px;
  font-weight: 600; }}
QTableCornerButton::section {{ background: {p.panel}; border: none; }}

/* Scrollbars */
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {p.border}; border-radius: 4px; min-height: 24px; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {p.border}; border-radius: 4px; min-width: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QProgressBar {{ background: {p.row}; border: 1px solid {p.border}; border-radius: 4px; height: 8px;
  text-align: center; font-size: 9px; }}
QProgressBar::chunk {{ background: {p.accent}; border-radius: 3px; }}
QSlider::groove:horizontal {{ height: 4px; background: {p.row}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {p.accent}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: #FFFFFF; border: 1px solid {p.accent}; width: 12px; margin: -5px 0;
  border-radius: 6px; }}
QTabBar::tab {{ background: transparent; color: {p.muted}; padding: 4px 10px; border: none;
  border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {p.text}; border-bottom: 2px solid {p.accent}; }}
QTabWidget::pane {{ border: none; }}
QMessageBox, QDialog, QInputDialog {{ background: {p.panel}; }}
QMenu {{ background: {p.panel}; border: 1px solid {p.border}; }}
QMenu::item:selected {{ background: {p.selected}; }}
"""
