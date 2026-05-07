class Styles:
    # Ferrari Racing Palette
    CLAUDE_BG = "#1A1A1A"
    CLAUDE_CARD = "#242424"
    CLAUDE_ACCENT = "#E01E22" # Official Ferrari Racing Red
    CLAUDE_BORDER = "#2E2E2E"
    
    TEXT_WHITE = "#E6E6E6"
    TEXT_MUTE = "#8E8E8E"
    
    # Functional Colors (Softer than Neon)
    SOFT_RED = "#FF5252"
    SOFT_GREEN = "#66BB6A"
    SOFT_BLUE = "#42A5F5"

    QSS = f"""
    * {{
        font-family: 'Formula1 Display Bold';
        color: {TEXT_WHITE};
        background-color: transparent; /* Let parents handle background usually */
    }}
    
    QMainWindow, QDialog, QMessageBox, QMenu, QAbstractItemView {{
        background-color: {CLAUDE_BG};
        color: {TEXT_WHITE};
    }}
    
    QWidget#MainContainer, QWidget#SettingsTab, QScrollArea, QFrame {{
        background-color: {CLAUDE_BG};
    }}
    
    /* Ensure all pages in the stack are opaque to prevent overlap bugs */
    QWidget#MainContainer, QWidget#SettingsTab {{
        background-color: {CLAUDE_BG};
    }}
    
    QTabWidget::pane {{
        border: none;
        background-color: transparent;
    }}
    
    QTabBar::tab {{
        background-color: transparent;
        color: {TEXT_MUTE};
        padding: 12px 30px;
        font-weight: bold;
        font-size: 11px;
        margin-right: 4px;
        border-bottom: 2px solid transparent;
    }}
    
    QTabBar::tab:selected {{
        color: {CLAUDE_ACCENT};
        border-bottom: 2px solid {CLAUDE_ACCENT};
    }}
    
    QFrame#TopBar {{
        background-color: {CLAUDE_BG};
        border: none;
    }}
    
    QPushButton#NavButton, QPushButton#NavButtonActive {{
        background-color: transparent;
        border: none;
        color: {TEXT_MUTE};
        font-family: 'Formula1 Display Bold';
        font-size: 11px;
        padding: 5px 10px;
        border-bottom: 2px solid transparent;
    }}
    
    QPushButton#NavButton:hover {{
        color: {TEXT_WHITE};
    }}
    
    QPushButton#NavButtonActive {{
        color: {CLAUDE_ACCENT};
        border-bottom: 2px solid {CLAUDE_ACCENT};
    }}

    QFrame#Sidebar {{
        background-color: {CLAUDE_BG};
        border-right: 1px solid {CLAUDE_BORDER};
        min-width: 240px;
    }}
    
    QLabel {{
        color: {TEXT_WHITE};
        font-weight: bold;
    }}
    
    QLabel#StatusLabel, QLabel#LinkLabel {{
        padding-left: 10px;
    }}
    
    QLabel#SettingsSmallLabel {{
        font-size: 12px;
        font-weight: bold;
    }}
    
    QLabel#SectionHeader {{
        color: {TEXT_MUTE};
        font-weight: bold;
        font-size: 9px;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-top: 10px;
    }}
    
    /* Claude-style Minimalist Inputs */
    QComboBox, QLineEdit, QCheckBox {{
        background-color: {CLAUDE_CARD};
        color: {TEXT_WHITE};
        border: 1px solid {CLAUDE_BORDER};
        border-radius: 12px;
        padding: 8px 12px;
        font-size: 12px;
        min-height: 38px;
        font-weight: bold;
    }}
    
    QComboBox:hover, QLineEdit:hover {{
        border: 1px solid {CLAUDE_ACCENT};
    }}
    
    QComboBox QAbstractItemView {{
        background-color: {CLAUDE_BG};
        color: {TEXT_WHITE};
        selection-background-color: {CLAUDE_ACCENT};
        selection-color: white;
        border: 1px solid {CLAUDE_BORDER};
        border-radius: 8px;
        outline: none;
    }}
    
    QComboBox::drop-down {{
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 30px;
        border-left: 1px solid {CLAUDE_BORDER};
        border-top-right-radius: 12px;
        border-bottom-right-radius: 12px;
    }}

    QComboBox::down-arrow {{
        width: 0px; 
        height: 0px; 
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-top: 6px solid {TEXT_MUTE};
    }}
    
    QComboBox::down-arrow:hover {{
        border-top: 6px solid {TEXT_WHITE};
    }}
    
    /* Claude-style Minimalist Buttons (Borderless) */
    QPushButton {{
        background-color: transparent;
        color: {TEXT_WHITE};
        border: none;
        border-radius: 10px;
        padding: 10px 15px;
        font-weight: bold;
        font-size: 11px;
        text-align: left;
    }}
    
    QPushButton:hover {{
        background-color: rgba(255, 255, 255, 0.05);
    }}
    
    QPushButton:pressed {{
        background-color: rgba(255, 255, 255, 0.1);
        padding-top: 11px; /* Visual "press" effect */
        padding-bottom: 9px;
    }}
    
    QPushButton#ActionAdd {{
        color: {CLAUDE_ACCENT};
        background-color: transparent;
    }}
    
    QPushButton#ActionAdd:hover {{
        background-color: rgba(224, 30, 34, 0.1);
    }}
    
    QPushButton#ActionAdd:pressed {{
        background-color: rgba(224, 30, 34, 0.2);
    }}

    QPushButton#ActionStart {{
        color: {SOFT_GREEN};
        background-color: transparent;
        text-align: center;
    }}
    
    QPushButton#ActionStart:hover {{
        background-color: rgba(102, 187, 106, 0.1);
    }}
    
    QPushButton#ActionStart:pressed {{
        background-color: rgba(102, 187, 106, 0.2);
    }}
    
    QPushButton#ActionStop {{
        color: {CLAUDE_ACCENT};
        background-color: transparent;
        text-align: center;
    }}
    
    QPushButton#ActionStop:hover {{
        background-color: rgba(224, 30, 34, 0.1);
    }}
    
    QPushButton#ActionStop:pressed {{
        background-color: rgba(224, 30, 34, 0.2);
    }}
    
    QPushButton#ActionSave {{
        background-color: {CLAUDE_ACCENT};
        color: white;
        text-align: center;
        font-weight: bold;
    }}
    
    QPushButton#ActionSave:hover {{
        background-color: #B0171B;
    }}
    
    QPushButton#ActionSave:pressed {{
        background-color: #8A1215;
        padding-top: 12px;
        padding-bottom: 8px;
    }}

    QPushButton#ActionBroadcast {{
        text-align: left;
    }}
    
    QPushButton#ActionBroadcast:hover {{
        background-color: rgba(255, 255, 255, 0.05);
    }}
    
    QPushButton#ActionBroadcast[active="true"] {{
        background-color: rgba(224, 30, 34, 0.2);
        border: 1px solid {CLAUDE_ACCENT};
        color: white;
    }}

    QPushButton#ActionGuide {{
        color: {TEXT_MUTE};
        font-size: 8px;
        padding: 5px 15px;
        background: transparent;
    }}
    
    QPushButton#ActionGuide:hover {{
        color: {TEXT_WHITE};
        background: rgba(255, 255, 255, 0.05);
    }}
    
    QScrollArea {{
        border: none;
        background-color: transparent;
    }}
    
    QFrame#DashboardCard {{
        background-color: {CLAUDE_CARD};
        border: 1px solid {CLAUDE_BORDER};
        border-radius: 24px;
    }}
    
    QLabel#MetricTitle {{
        color: {TEXT_MUTE};
        font-size: 10px;
        font-weight: bold;
        letter-spacing: 0.5px;
    }}
    
    QLabel#MetricValue {{
        color: {TEXT_WHITE};
        font-family: 'Orbitron', sans-serif;
        font-size: 28px;
        font-weight: bold;
        letter-spacing: -1px;
    }}
    
    QLabel#MetricAvg {{
        color: {TEXT_MUTE};
        font-size: 10px;
        font-weight: bold;
    }}
    
    /* ScrollBar Styling (Claude-style thin) */
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical {{
        background: {CLAUDE_BORDER};
        min-height: 20px;
        border-radius: 4px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        border: none;
        background: none;
    }}
    """
